#include "codexion.h"
#include <assert.h>

// Fix the arrival order independently of OS thread scheduling.
static void check(t_scheduler policy, int second, long last, int first_wins,
	int second_wins)
{
	t_table table = {.scheduler = policy, .time_to_burnout = 100};
	t_dongle dongles[4] = {0};
	t_coder coders[4] = {0};

	table.wait_heap = heap_create(4);
	assert(table.wait_heap);
	for (int i = 0; i < 4; i++)
	{
		coders[i].id = i;
		coders[i].table = &table;
		coders[i].left_dongle = &dongles[i];
		coders[i].right_dongle = &dongles[(i + 1) % 4];
	}
	coders[0].last_compile_start = 50;
	coders[second].last_compile_start = last;
	enqueue_request(&coders[0]);
	enqueue_request(&coders[second]);
	assert(has_priority(&coders[0]) == first_wins);
	assert(has_priority(&coders[second]) == second_wins);
	heap_free(table.wait_heap);
}

int main(void)
{
	check(FIFO, 1, 10, 1, 0); // arrival order
	check(EDF, 1, 10, 0, 1);  // earlier deadline
	check(EDF, 1, 50, 1, 0);  // tie
	check(FIFO, 3, 10, 1, 0); // wraparound neighbours
	check(EDF, 2, 10, 1, 1);  // independent dongles
	puts("PASS: 5 scheduler cases");
	return 0;
}
