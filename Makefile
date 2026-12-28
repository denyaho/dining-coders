NAME = codexion

CC = gcc
CFLAGS = -Wall -Wextra -Werror -pthread

INCLUDES = -I includes

SRCS = src/main.c \
src/parse.c \
src/init.c \
src/init_coders.c \
src/clean.c \
src/simulate.c \
src/coder_routine.c \
src/monitor.c \
src/actions.c \
src/dongle.c \
src/scheduler.c \
src/heap.c \
src/heap_utils.c \
src/stop.c \
src/print.c \
src/time.c


OBJS = $(SRCS:.c=.o)
HEADERS = includes/codexion.h

all: $(NAME)

$(NAME): $(OBJS)
	$(CC) $(CFLAGS) $(OBJS) -o $(NAME)

%.o: %.c $(HEADERS)
	$(CC) $(CFLAGS) $(INCLUDES) -c $< -o $@

clean:
	rm -f $(OBJS)
fclean: clean
	rm -f $(NAME)

re: fclean all

debug: CFLAGS += -g -O0 -fsanitize=address
debug: all

.PHONY: all clean fclean re debug

.PHONY: test
test:
	@set -e; tmp=$$(mktemp -d); trap 'rm -f "$$tmp/hooks.o" "$$tmp/test"; rmdir "$$tmp"' EXIT; \
	$(CC) $(CFLAGS) $(INCLUDES) -c tests/cleanup.c -o "$$tmp/hooks.o"; \
	$(CC) $(CFLAGS) $(INCLUDES) -Dmain=codexion_main -Dfree=test_free \
		-Dpthread_create=test_create -Dpthread_join=test_join \
		-Dpthread_mutex_init=test_mutex_init -Dpthread_mutex_destroy=test_mutex_destroy \
		-Dpthread_cond_init=test_cond_init -Dpthread_cond_destroy=test_cond_destroy \
		$(SRCS) "$$tmp/hooks.o" -o "$$tmp/test"; \
	"$$tmp/test"

.PHONY: test-runtime
test-runtime: $(NAME)
	@set -e; tmp=$$(mktemp -d); trap 'rm -f "$$tmp/scheduler"; rmdir "$$tmp"' EXIT; \
	$(CC) $(CFLAGS) $(INCLUDES) tests/scheduler.c src/scheduler.c \
		src/heap.c src/heap_utils.c -o "$$tmp/scheduler"; \
	"$$tmp/scheduler"
	python3 tests/runtime.py
