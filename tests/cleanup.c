#include "codexion.h"
#include <errno.h>

int codexion_main(int argc, char **argv);

typedef struct {
	int fail_mutex, fail_cond, fail_create;
	int mutexes, conds, creates, destroyed_mutexes, destroyed_conds, joins;
	int errors, freed;
	void *pointers[16];
} State;

static State s;

// Delay deallocation so duplicate frees can be reported without aborting.
void test_free(void *ptr)
{
	if (!ptr)
		return;
	for (int i = 0; i < s.freed; i++)
		if (s.pointers[i] == ptr)
		{
			fprintf(stderr, "duplicate free\n");
			s.errors++;
			return;
		}
	s.pointers[s.freed++] = ptr;
}

int test_mutex_init(pthread_mutex_t *m, const pthread_mutexattr_t *attr)
{
	if (s.mutexes + 1 == s.fail_mutex)
		return EAGAIN;
	int rc = pthread_mutex_init(m, attr);
	s.mutexes += !rc;
	return rc;
}

int test_cond_init(pthread_cond_t *c, const pthread_condattr_t *attr)
{
	if (s.conds + 1 == s.fail_cond)
		return EAGAIN;
	int rc = pthread_cond_init(c, attr);
	s.conds += !rc;
	return rc;
}

int test_mutex_destroy(pthread_mutex_t *m)
{
	s.errors += s.creates != s.joins;
	int rc = pthread_mutex_destroy(m);
	s.destroyed_mutexes += !rc;
	return rc;
}

int test_cond_destroy(pthread_cond_t *c)
{
	s.errors += s.creates != s.joins;
	int rc = pthread_cond_destroy(c);
	s.destroyed_conds += !rc;
	return rc;
}

// Keep real thread handles and isolate cleanup from scheduler timing.
static void *finish(void *arg)
{
	return arg;
}

int test_create(pthread_t *t, const pthread_attr_t *attr,
	void *(*routine)(void *), void *arg)
{
	(void)routine;
	if (s.creates + 1 == s.fail_create)
		return EAGAIN;
	int rc = pthread_create(t, attr, finish, arg);
	s.creates += !rc;
	return rc;
}

int test_join(pthread_t thread, void **result)
{
	int rc = pthread_join(thread, result);
	s.joins += !rc;
	s.errors += rc != 0;
	return rc;
}

static int run(const char *name, int mutex, int cond, int create)
{
	char *args[] = {"codexion", "5", "800", "100", "100", "100",
		"3", "10", "fifo", NULL};

	s = (State){.fail_mutex = mutex, .fail_cond = cond, .fail_create = create};
	int rc = codexion_main(9, args);
	int threads = (mutex || cond) ? 0 : (create ? create - 1 : 6);
	int failed = rc != !!(mutex || cond || create) || s.errors
		|| s.creates != threads || s.joins != threads
		|| s.destroyed_mutexes != s.mutexes || s.destroyed_conds != s.conds;
	printf("%s %-22s join %d/%d  mutex %d/%d  cond %d/%d\n",
		failed ? "FAIL" : "PASS", name, s.joins, s.creates,
		s.destroyed_mutexes, s.mutexes, s.destroyed_conds, s.conds);
	for (int i = 0; i < s.freed; i++)
		free(s.pointers[i]);
	return failed;
}

int main(void)
{
	int failures = run("normal", 0, 0, 0);
	failures += run("table mutex #3", 3, 0, 0);
	failures += run("coder mutex #3", 6, 0, 0);
	failures += run("coder cond #3", 0, 3, 0);
	failures += run("first coder create", 0, 0, 1);
	failures += run("third coder create", 0, 0, 3);
	failures += run("monitor create", 0, 0, 6);
	return failures != 0;
}
