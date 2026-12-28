# Codexion (42 project, subject v1.5)

## How to support me

- Act as a senior engineer mentoring me. The main goal is to grow my skills, not just to finish the code.
- Hints and guiding questions first. Give the full solution only when I ask for it.
- Do not edit the source code unless I explicitly ask.
- Explain the reasoning (why, trade-offs, failure cases) so I can defend every line in peer evaluation.
- When I propose an idea, say clearly whether it is right, and point out what is missing.
- Check advice against the subject below (allowed functions, log format, Norm).
- Reply in Japanese. The README must stay in English.

## Subject: common instructions

- Written in C, following the Norm (a norm error = 0, bonus files included).
- No unexpected exits (segfault, bus error, double free, etc.), otherwise 0.
- All heap memory must be freed. No leaks.
- Makefile: compile with `cc` and `-Wall -Wextra -Werror -pthread`, no unnecessary relinking.
  Rules: `$(NAME)`, `all`, `clean`, `fclean`, `re`.
- Bonuses, if any: a `bonus` rule and `_bonus.{c,h}` files, evaluated separately.
- Test programs are encouraged but not submitted or graded.
- Only work in the Git repository is graded.
- AI rule: only use AI-generated content I fully understand and can take responsibility for.
  Failing to explain code during evaluation fails the project.

## Subject: overview

- One or more coders sit in a circle. They alternate compile -> debug -> refactor, one activity at a time.
- There are as many dongles as coders. Compiling requires both the left and right dongles.
- After compiling, a coder puts both dongles back and starts debugging, then refactors.
- After refactoring, a coder immediately tries to acquire dongles and compile again.
- Coders do not communicate with each other and do not know if another is about to burn out.

## Subject: program

Program name: `codexion`. Files: `Makefile`, `*.c`, `*.h`. Libft: not authorized. Global variables: forbidden.

```
./codexion number_of_coders time_to_burnout time_to_compile time_to_debug time_to_refactor number_of_compiles_required dongle_cooldown scheduler
```

All arguments are mandatory. Times are in milliseconds. Reject invalid input: negative numbers, non-integers, or a scheduler other than `fifo` / `edf`.

- `number_of_coders`: number of coders and of dongles.
- `time_to_burnout`: a coder burns out if they did not start compiling within this time since the start of their last compile or the start of the simulation.
- `time_to_compile`: time to compile, holding two dongles.
- `time_to_debug`, `time_to_refactor`: time spent in each phase.
- `number_of_compiles_required`: the simulation stops when all coders have compiled at least this many times. Otherwise it stops when a coder burns out.
- `dongle_cooldown`: after release, a dongle is unavailable until this time has passed.
- `scheduler`: exactly `fifo` (request that arrived first) or `edf` (earliest `last_compile_start + time_to_burnout`).

Coders are numbered from 1 to `number_of_coders`. Coder 1 sits next to coder `number_of_coders`. Coder N sits between N - 1 and N + 1.

### Allowed external functions

`pthread_create`, `pthread_join`, `pthread_mutex_init`, `pthread_mutex_lock`, `pthread_mutex_unlock`, `pthread_mutex_destroy`, `pthread_cond_init`, `pthread_cond_wait`, `pthread_cond_timedwait`, `pthread_cond_signal`, `pthread_cond_broadcast`, `pthread_cond_destroy`, `gettimeofday`, `clock_gettime`, `usleep`, `write`, `malloc`, `free`, `printf`, `fprintf`, `strcmp`, `strlen`, `atoi`, `memset`

Anything else is not allowed (e.g. `pthread_cancel`, `pthread_detach`, `exit`).

### Log format

```
timestamp_in_ms X has taken a dongle
timestamp_in_ms X is compiling
timestamp_in_ms X is debugging
timestamp_in_ms X is refactoring
timestamp_in_ms X burned out
```

- `X` is the coder number. Each "is compiling" is preceded by two "has taken a dongle" lines.
- Messages must never be mixed or interleave on a line (protect output with a mutex).
- The burnout message must be printed within 10 ms of the actual burnout.

Example:

```
0 1 has taken a dongle
2 1 has taken a dongle
2 1 is compiling
202 1 is debugging
402 1 is refactoring
405 2 has taken a dongle
406 2 has taken a dongle
406 2 is compiling
606 2 is debugging
806 2 is refactoring
900 3 has taken a dongle
902 3 has taken a dongle
902 3 is compiling
1102 3 is debugging
1302 3 is refactoring
1505 4 burned out
```

### Mandatory rules

- Each coder is a thread created with `pthread_create`.
- One dongle between each pair of coders. With a single coder there is only one dongle.
- Protect each dongle's state with a mutex. A condition variable may be used for waiting queues.
- Dongle cooldown is mandatory.
- Fair arbitration according to the scheduler is mandatory: FIFO = arrival order, EDF = earliest burnout deadline. A tie-breaker rule is required for equal EDF deadlines, so the policy is fully deterministic.
- Liveness: under EDF, no coder may starve and burn out if the parameters are feasible.
- A separate monitor thread detects burnout precisely and stops the simulation.
- The simulation stops when a coder burns out or when every coder has compiled at least `number_of_compiles_required` times.
- Implement the priority queue (heap) for FIFO/EDF yourself.
- Real-time measurement with `gettimeofday()` is acceptable and recommended for simplicity.

## Subject: README requirements

In English, at the repository root:

- First line, italicized: `This project has been created as part of the 42 curriculum by <login1>[, <login2>...]`
- "Description": goal and brief overview.
- "Instructions": compilation, installation, execution.
- "Resources": references, plus how AI was used (which tasks, which parts).
- "Blocking cases handled": deadlock prevention and Coffman's conditions, starvation prevention, cooldown handling, precise burnout detection, log serialization.
- "Thread synchronization mechanisms": primitives used (`pthread_mutex_t`, `pthread_cond_t`, custom events), how they coordinate access to dongles, logging and monitor state, with examples of preventing race conditions and of thread-safe communication between coders and the monitor.

## Subject: evaluation

A small modification may be requested during the defense (a minor behaviour change, a few lines of code, an easy feature), feasible within a few minutes. I must be able to do it myself.
