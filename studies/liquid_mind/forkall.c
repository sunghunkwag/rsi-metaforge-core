/* A fork that takes all threads of a process along, so that an engine can be copied with everything that goes on in it (see forks.py).
 *
 * The other threads are called to a halt by a signal, each in a handler on its own stack. The process is forked without its library knowing of it. In the child every one of them is given a new body in the kernel, with its old
 * stack and its old thread-local memory, and comes back from the handler as if nothing had happened. Linux on x86-64.
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <linux/futex.h>
#include <sched.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

#define MOST 256
#define PATIENCE 12000                                                      /* naps, some ten seconds */
#define HALT SIGSYS                                                         /* the one that even renderers leave open, who shut out all others */

static struct { void *back[8], *tls; int tid, *name; } seat[MOST];
static int asked[MOST], came, ready, go, left;
static char spare[MOST][8192] __attribute__((aligned(16)));

static int *name_of(void *tls, int tid) {                                   /* where the library keeps the number of a thread */
    int *p = tls;
    for (int i = 0; i < 700; i += 2) if (p[i] == tid) return p + i;         /* at the odd places lie the upper halves of addresses, which may look like one */
    return 0;
}

static void __attribute__((noinline)) halt(int sig) {
    int kept = errno, me = __atomic_fetch_add(&came, 1, __ATOMIC_SEQ_CST);
    (void)sig;
    seat[me].tls = __builtin_thread_pointer();
    seat[me].tid = syscall(SYS_gettid);
    seat[me].name = name_of(seat[me].tls, seat[me].tid);
    if (__builtin_setjmp(seat[me].back) == 0) {
        __atomic_fetch_add(&ready, 1, __ATOMIC_SEQ_CST);
        while (!__atomic_load_n(&go, __ATOMIC_SEQ_CST)) syscall(SYS_futex, &go, FUTEX_WAIT_PRIVATE, 0, 0, 0, 0);
    }
    __atomic_fetch_add(&left, 1, __ATOMIC_SEQ_CST);
    errno = kept;
}

static int rise(void *me) { __builtin_longjmp(seat[(long)me].back, 1); return 0; }

static void nap(int i) { struct timespec t = {0, i < 2000 ? 20000 : 1000000}; nanosleep(&t, 0); }

static int gone(int pid, int n) {                                           /* how many of those that were asked have ended instead of coming to a halt */
    int out = 0;
    for (int i = 0; i < n; i++) {
        int here = 0;
        for (int j = 0; j < __atomic_load_n(&ready, __ATOMIC_SEQ_CST); j++) here |= seat[j].tid == asked[i];
        out += !here && syscall(SYS_tgkill, pid, asked[i], 0) && errno == ESRCH;
    }
    return out;
}

/* The number of the child, 0 in the child itself, or the negative of what went wrong. The child belongs to whoever this process belongs to. */
int forkall(void) {
    int self = syscall(SYS_gettid), pid = syscall(SYS_getpid), n = 0, err = 0;
    struct sigaction now, before;
    memset(&now, 0, sizeof now);
    now.sa_handler = halt;
    now.sa_flags = SA_RESTART;
    sigfillset(&now.sa_mask);
    if (sigaction(HALT, &now, &before)) return -errno;
    came = ready = go = left = 0;
    DIR *all = opendir("/proc/self/task");
    if (!all) return -errno;
    for (struct dirent *e; (e = readdir(all));) {
        int t = atoi(e->d_name);
        if (t <= 0 || t == self) continue;
        if (n == MOST) { err = EAGAIN; break; }
        asked[n] = t;
        if (!syscall(SYS_tgkill, pid, t, HALT)) n++;
    }
    for (int i = 1; __atomic_load_n(&ready, __ATOMIC_SEQ_CST) < n; i++) {   /* until all have halted nothing may be asked of the library that one of them could hold */
        nap(i);
        if (i % 1000 == 0 && __atomic_load_n(&ready, __ATOMIC_SEQ_CST) + gone(pid, n) >= n) break;
        if (i == PATIENCE) { err = EDEADLK; break; }
    }
    int many = __atomic_load_n(&ready, __ATOMIC_SEQ_CST), *name = name_of(__builtin_thread_pointer(), self);
    long child = -1;
    if (!err && (child = syscall(SYS_clone, SIGCHLD | CLONE_PARENT, 0, 0, 0, 0)) < 0) err = errno;
    if (child == 0) {
        int me = syscall(SYS_set_tid_address, name);
        if (name) *name = me;
        left = 0;
        for (long i = 0; i < many; i++)
            if (clone(rise, spare[i] + sizeof spare[i] - 64, CLONE_VM | CLONE_FS | CLONE_FILES | CLONE_SIGHAND | CLONE_THREAD | CLONE_SYSVSEM | CLONE_SETTLS | (seat[i].name ? CLONE_PARENT_SETTID | CLONE_CHILD_CLEARTID : 0),
                      (void *)i, seat[i].name, seat[i].tls, seat[i].name) < 0) syscall(SYS_exit_group, 1);
    } else {
        __atomic_store_n(&go, 1, __ATOMIC_SEQ_CST);
        syscall(SYS_futex, &go, FUTEX_WAKE_PRIVATE, MOST, 0, 0, 0);
    }
    for (int i = 0; __atomic_load_n(&left, __ATOMIC_SEQ_CST) < (child == 0 ? many : __atomic_load_n(&came, __ATOMIC_SEQ_CST)) && i < PATIENCE; i++) nap(i);
    if (child == 0 && __atomic_load_n(&left, __ATOMIC_SEQ_CST) < many) syscall(SYS_exit_group, 1);         /* a copy that is not whole is none */
    closedir(all);
    if (!err) sigaction(HALT, &before, 0);                                  /* where one did not come, it may still come later */
    return child == 0 ? 0 : err ? -err : (int)child;
}
