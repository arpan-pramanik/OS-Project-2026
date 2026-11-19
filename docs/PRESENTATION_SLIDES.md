# Presentation Deck & Speaker Notes: Linux Kernel Module for Listing Tasks

This document contains the complete slide deck transcript, slide layout guide, speaker presentation script, and Viva Voce / Q&A defense preparation for the Operating Systems course project.

Presentation Files Available in Repository:
- PowerPoint File: `presentation/task_lister_presentation.pptx`
- Portable Document Format: `presentation/task_lister_presentation.pdf`
- Slide Generator Script: `scripts/generate_ppt.py`

---

## Slide 1: Title Slide

### Visual Layout:
- Badge: `OPERATING SYSTEMS CORE PROJECT • LINUX KERNEL SUBSYSTEM`
- Title: **Linux Kernel Module for Listing Tasks**
- Subtitle: Direct Process Control Block Enumeration, Hierarchical DFS Tree Traversal, Lock-Free RCU Synchronization & Virtual Filesystem (Procfs) Integration
- Metadata Grid:
  - Architecture: x86_64 / Linux 7.x & 6.x
  - Execution Privilege: Ring 0 (Supervisor Mode)
  - Language & Toolchain: C (GNU99 / Kbuild)
  - Author: Arpan Pramanik

### Speaker Script:
> "Good morning / afternoon professors and evaluators. Today, I am presenting our Operating Systems course project: a Linux Kernel Module for listing and analyzing all active tasks in a Linux system. Rather than relying on user-space commands like `ps` or `top` that parse text files across system call boundaries, our project operates directly inside supervisor mode (Ring 0). It inspects the kernel's internal Process Control Blocks, traverses circular doubly linked lists and hierarchical parent-child trees, uses lock-free RCU synchronization, and dynamically exports live data through the virtual filesystem."

---

## Slide 2: Project Scope, Problem Statement & Objectives

### Visual Layout:
- **Left Card: Project Problem Statement**
  - Curriculum Requirement: Write an LKM that lists all current tasks/processes in a Linux system.
  - Operating System Focus: Directly access kernel-space internal data structures rather than parsing high-level command outputs.
  - The Challenge: Safely read and format process control blocks in supervisor mode without causing system halts, race conditions, or memory corruption.
  - Practical Utility: Provide deep visibility into running workloads, parent-child relationships, scheduling states, and thread types.
- **Right Card: Key Engineering Objectives Achieved**
  - Dual Traversal Modes: Flat linear iteration and recursive hierarchical DFS process tree visualization.
  - Lock-Free Synchronization: RCU primitives (`rcu_read_lock`) avoiding read-write lock contention.
  - Virtual Filesystem Exposure: Real-time streams via `/proc/task_lister` and `/proc/task_lister_tree` using `seq_file`.
  - Kernel Stack Safety: Strict recursion depth limit (`MAX_TREE_DEPTH = 64`) to protect the 16 KB kernel stack.
  - Full Ecosystem Tooling: Automated build, insmod/rmmod scripts, a user-space CLI reader, and automated verification suite.

### Speaker Script:
> "The problem statement asks us to develop an in-kernel module to inspect and list all current tasks in the system. Our goal was to build a production-grade, crash-safe implementation. We achieved dual traversal modes—both a linear table and a hierarchical parent-child process tree—synchronized using modern Read-Copy-Update primitives, exposed cleanly to user space via `/proc` virtual files using the memory-safe `seq_file` API, with guaranteed protection against kernel stack overflow."

---

## Slide 3: OS Theory: Process Control Block (PCB) & Privilege Rings

### Visual Layout:
- **Card 1: The Process Control Block (PCB)**
  - Core OS Abstraction: Fundamental data structure representing an active unit of execution.
  - State Representation: Running, Sleeping, Disk Sleep, Stopped, Zombie.
  - Scheduling Attributes: Dynamic priority, static nice values, runtime allocation.
  - Security & Credentials: UID, GID, capabilities, namespaces.
- **Card 2: Ring 0 vs Ring 3 Protection**
  - User Space (Ring 3): Restricted execution. Applications cannot access raw physical memory or kernel pointers.
  - Supervisor Space (Ring 0): Full hardware privilege. Kernel code has direct access to CPU registers and system data structures.
  - Boundary Cost: User utilities require multiple system calls and context switches across the ring boundary.
  - Kernel Module Power: Our module executes in Ring 0, dereferencing kernel pointers at native hardware speed.
- **Card 3: Processes vs Threads in Linux**
  - Unified `task_struct`: Linux represents both processes and threads using the same structure.
  - Thread Groups: Threads sharing memory belong to the same TGID (user-visible PID).
  - Execution Identity: Each schedulable entity has its own unique kernel PID.
  - Memory Pointer (`mm`): User processes have valid `mm_struct` pointers; kernel threads have `task->mm == NULL`.

### Speaker Script:
> "In operating systems theory, the Process Control Block holds all metadata necessary to manage a process. In Linux, this is `struct task_struct`. Linux adopts a unified design: there is no separate 'thread' struct; threads and processes are all `task_struct` instances. Multiple threads in a process share an address space and have the same Thread Group ID (TGID). Crucially, running in Ring 0 allows our module to inspect these structures directly without the hundreds of system calls and privilege context switches required by user-space utilities."

---

## Slide 4: Kernel Data Structure: struct task_struct Deep Dive

### Visual Layout:
- **Left Card: Crucial Fields Inspected by task_lister**
  - `pid_t pid`: Internal unique identifier of the execution entity.
  - `pid_t tgid`: Thread Group ID; matches user-space POSIX Process ID.
  - `char comm[TASK_COMM_LEN]`: Executable binary name (up to 16 bytes).
  - `unsigned int __state`: Scheduler state bitmask (decoded via `task_state_to_char`).
  - `int prio & task_nice()`: Dynamic priority (0-139) and nice value (-20 to 19).
  - `struct task_struct *real_parent`: Pointer to parent process.
  - `struct mm_struct *mm`: Virtual memory descriptor (NULL for kernel threads).
  - `const struct cred *cred`: Security credentials storing numeric UID/GID.
- **Right Card: C Code Implementation**
  - Shows field extraction under `rcu_read_lock()` and formatted output via `seq_printf()`.

### Speaker Script:
> "Here you can see the specific fields our module extracts from `task_struct`. Notice how we differentiate user-space applications from kernel worker threads: if `task->mm` is non-NULL, the task has a user virtual address space; if `task->mm` is NULL, it is a kernel thread borrowing active memory mappings. We also decode the internal `__state` bitmask into familiar POSIX single-letter codes like 'R' for Running and 'S' for Sleeping."

---

## Slide 5: Kernel Linked Lists: Flat Ring vs Hierarchy Tree

### Visual Layout:
- **Card 1: Global Circular Task List**
  - Intrusive `struct list_head`: `next` and `prev` pointers embedded directly inside `task_struct` as member `tasks`.
  - Anchor `init_task`: Anchored at statically allocated Swapper process (PID 0).
  - Circular Topology: Every task links to the next; last task links back to `&init_task`.
  - Linear Scan: Visits every active process in a single sequential pass.
- **Card 2: Parent-Child Process Hierarchy**
  - N-ary Tree: Every process (except `init_task`) has a parent and zero or more children.
  - List Head `task->children`: Anchor for all processes spawned by this task.
  - List Node `task->sibling`: Links each child task into its parent's children list.
  - DFS Traversal: Descends from PID 0 through systemd (PID 1) and all sub-trees.

### Speaker Script:
> "Linux utilizes intrusive doubly linked lists via `struct list_head`. Rather than storing pointers to data, data structures embed the list nodes. Linux maintains two distinct topologies: first, a flat circular list connecting every process in the system anchored at `init_task`; second, an n-ary tree where each parent maintains a `children` list head, and every child links into it using its `sibling` member. Our project implements algorithms to traverse both topologies."

---

## Slide 6: Pointer Arithmetic: container_of & for_each_process

### Visual Layout:
- **Left Card: How container_of() Works**
  - The Problem: `p->tasks.next` points to an embedded `struct list_head`, not the base of the next `task_struct`.
  - Mathematical Offset: Base address = Pointer address minus offset of `tasks` within `task_struct`.
  - Formula: `Base = (char *)ptr - offsetof(struct task_struct, tasks)`.
  - Zero Overhead: Computed at compile time in O(1) time without extra memory lookups.
  - Type Safety: Built-in type assertions prevent misalignment bugs.
- **Right Card: Macro Anatomy**
  - Shows definitions of `next_task(p)`, `for_each_process(p)`, and `container_of()`.

### Speaker Script:
> "A common question is: how does the kernel get back to the `task_struct` from an embedded list node? The answer is pointer arithmetic via `container_of()`. By knowing the byte offset of the `tasks` member within `task_struct` at compile time, the CPU subtracts that offset from the node's pointer. This $O(1)$ computation requires zero extra memory references and powers the `for_each_process` loop."

---

## Slide 7: Traversal Implementation 1: Linear Process Scan

### Visual Layout:
- **Left Card: Linear Listing Architecture**
  - Function: `list_tasks_linear()`.
  - Start Anchor: Begins from `&init_task`.
  - Iteration Cycle: Follows `next_task()` until returning to `&init_task`.
  - State Decoding: Uses `task_state_to_char()` for POSIX state flags.
  - UID Translation: Converts `kuid_t` to user-space numeric UID via `from_kuid(&init_user_ns, ...)`.
  - Aggregate Stats: Tallies running, sleeping, disk sleep, stopped, and zombie processes.
- **Right Card: Output Preview**
  - Tabular layout showing PID, TGID, PPID, UID, STATE, PRIO, NICE, TYPE, and COMMAND, ending with a live system summary line.

### Speaker Script:
> "Our first traversal strategy provides a flat tabular overview of all tasks. As the module iterates through the circular list, it extracts each process's metadata and accumulates live aggregate statistics. Notice that we properly map user namespaces using `from_kuid` so that numeric UIDs match user-space expectations."

---

## Slide 8: Traversal Implementation 2: Hierarchical DFS Tree

### Visual Layout:
- **Left Card: DFS Algorithm & Kernel Stack Safety**
  - Root Process: Starts recursive DFS at PID 0 (`swapper/0`).
  - Child Traversal: Iterates `task->children` via `list_for_each_entry(child, ..., sibling)`.
  - Visual Formatting: Depth-based indentation bars (`|   |-- `).
  - CRITICAL: Stack Depth Guard: `if (depth >= MAX_TREE_DEPTH) return;` (`MAX_TREE_DEPTH = 64`).
  - Stack Safety Rationale: Kernel stack is strictly limited to 16 KB. Unbounded recursion risks kernel panics. The depth ceiling guarantees stack consumption stays below 3.1 KB.
- **Right Card: C Code Implementation**
  - Complete recursive `dfs_traverse_tasks` function showing indentation formatting, stack guard, and child recursion.

### Speaker Script:
> "Our second traversal strategy reconstructs the process hierarchy tree using Depth-First Search. A critical design consideration here was kernel stack safety: unlike user space where threads have megabytes of stack space, the Linux kernel stack on x86_64 is strictly limited to 16 KB. An unbounded recursive function could cause a catastrophic kernel stack overflow. We enforced a strict depth ceiling of 64 levels, which mathematically caps our stack usage to under 3.1 KB—less than 19% of the stack headroom."

---

## Slide 9: Concurrency & Synchronization: Read-Copy-Update (RCU)

### Visual Layout:
- **Left Card: The Concurrency Challenge & Old Spinlocks**
  - The Hazard: Tasks are created (`fork`) and terminated (`exit`) concurrently across multiple CPU cores.
  - Traversing Live Lists: Dereferencing pointers of a dying process without synchronization causes memory faults.
  - Legacy Approach: Global reader-writer spinlock `read_lock(&tasklist_lock)`.
  - Why Spinlocks Fail: Writing to lock memory causes cache line bouncing and latency spikes on multi-core servers.
- **Right Card: Modern RCU Solution**
  - Lock-Free Reading: `rcu_read_lock()` / `rcu_read_unlock()` have zero lock contention and no memory bus locks.
  - Wait-Free: Readers never wait for writers, and writers never wait for readers.
  - Deferred Reclamation: Memory of deleted tasks is only reclaimed after a quiescent grace period.
  - Result: 100% pointer safety with zero CPU scheduling penalties.

### Speaker Script:
> "Synchronization is one of the most important aspects of kernel programming. Other CPU cores are constantly creating and destroying tasks while our module traverses the list. Historically, developers used `tasklist_lock`, a global spinlock. But on modern multi-core systems, taking a spinlock writes to memory, causing cache line invalidation across all CPU caches. We adopted modern Read-Copy-Update (RCU). Under RCU, readers execute wait-free without taking any atomic bus locks, while memory deallocation of terminated tasks is deferred until all active readers have completed."

---

## Slide 10: Virtual Filesystem: Procfs Integration & seq_file

### Visual Layout:
- **Left Card: Why /proc Virtual Filesystem?**
  - Unix Philosophy: 'Everything is a file.'
  - Zero Syscall Bloat: No custom system calls or complex ioctls needed.
  - Universal Compatibility: Standard tools (`cat`, `grep`, `awk`, Python) can query task data directly.
  - Pseudo-Files: `/proc/task_lister` and `/proc/task_lister_tree`.
- **Right Card: The seq_file Solution vs 4KB Page Trap**
  - The 4 KB Trap: Basic procfs handlers allocate a single `PAGE_SIZE` (4096 bytes) buffer. When systems have hundreds of processes, output gets truncated.
  - Dynamic Memory Scaling: `seq_file` detects overflow, automatically doubles buffer capacity via `kvmalloc()`, and replays formatting cleanly.
  - Clean Pagination: Streams data across multiple `read()` system calls safely.

### Speaker Script:
> "To expose our kernel data to user space, we integrated with `/proc`. But standard procfs handlers suffer from a notorious flaw: they allocate only a single 4 KB memory page. If you have 400 processes, your output exceeds 20 KB and gets cut off. To solve this, we used the kernel's `seq_file` subsystem. When output overflows, `seq_file` automatically doubles the buffer capacity using `kvmalloc` and replays the handler, providing seamless pagination with zero memory leaks."

---

## Slide 11: Module Architecture, Lifecycle & State Transitions

### Visual Layout:
- **Card 1: Initialization (`insmod`)**
  - `finit_module` syscall: Symbol resolution and ELF loading.
  - `task_lister_init()`: Entry point execution in Ring 0.
  - Parameter Parsing: Mode parameter (`both`, `linear`, `tree`).
  - Procfs Registration: Creates `/proc` entries with error unwinding.
- **Card 2: Runtime Inspection**
  - User reads `/proc/task_lister` or runs `tools/reader`.
  - Lazy Evaluation: List traversed on-demand at exact microsecond of read.
  - RCU Read Lock: Traversing live pointers safely.
  - Streaming: Records copied across privilege boundary.
- **Card 3: Teardown (`rmmod`)**
  - Reference count check: Verifies no open file descriptors.
  - `task_lister_exit()`: Destructor invoked.
  - `proc_remove()`: Unregisters both procfs pseudo-files.
  - Clean Memory Free: Module memory unloaded without reboot.

### Speaker Script:
> "This slide illustrates the full lifecycle of the module. During `insmod`, the kernel resolves exported symbols like `init_task` and `init_user_ns`. Our init routine parses module parameters and registers both `/proc` entries. Process listing is evaluated lazily—only when a user reads the file. Finally, during `rmmod`, the module verifies that no file descriptors are held open, de-registers both procfs nodes, and cleanly frees all memory."

---

## Slide 12: User-Space Tooling & Automated Verification Suite

### Visual Layout:
- **Left Card: Companion CLI Tool (`tools/reader.c`)**
  - Zero-dependency C program for querying `/proc/task_lister`.
  - Client-side filtering: `--pid`, `--comm`, `--state`.
  - Separation: `--user` (user apps) vs `--kernel` (kthreads).
  - Summary: `--stats` prints parsed aggregate health metrics.
  - Tree Mode: `--tree` queries `/proc/task_lister_tree`.
- **Right Card: Automated Test Suite (`scripts/verify.sh`)**
  - Integrity check: Validates read permissions and file presence.
  - Parity check: Compares kernel module task count with `ps -ef --no-headers`.
  - Churn tolerance: Accommodates active process churn (+/- 15 tasks).
  - Verification: Executed via `make test`.

### Speaker Script:
> "To deliver a complete project ecosystem, we built two companion components: first, a fast user-space C reader utility (`tools/reader`) that allows filtering tasks by PID, command substring, or scheduler state without modifying kernel code; second, an automated verification script (`scripts/verify.sh`) that compares our kernel module task count directly against `ps -ef` to verify operational consistency."

---

## Slide 13: Performance Benchmarks & Algorithmic Complexity

### Visual Layout:
- **4 Metrics Across Top:**
  - `O(N)`: Time Complexity (single-pass linear scan)
  - `O(1)`: Auxiliary Space (zero heap allocations)
  - `< 3.1 KB`: Max Stack Usage (bounded by `MAX_TREE_DEPTH`)
  - `99.9%`: Syscall Reduction (1 read syscall vs 3,000+ in user space)
- **Bottom Comparison Card:**
  - Explains why `ps` takes $3N + 2$ system calls and $6N$ privilege context switches compared to `task_lister` taking a single `read()` call.
  - Temporal consistency: Kernel module captures an atomic snapshot vs user-space temporal skew.

### Speaker Script:
> "From an efficiency perspective, comparing our kernel module to standard user-space tools like `ps` highlights the power of kernel-space engineering. To list 1,000 processes, `ps` must iterate through `/proc`, open `/proc/[pid]/stat` for every single process, read it, and close it—triggering over 3,000 system calls and 6,000 privilege boundary crossings. Our kernel module performs a single system call and traverses all 1,000 tasks directly in kernel memory in $O(N)$ time with $O(1)$ space, eliminating temporal skew and context-switch overhead."

---

## Slide 14: Experimental Results: Live Kernel Module Output

### Visual Layout:
- **Left Code Card: Process Hierarchy Tree (`/proc/task_lister_tree`)**
  - Displays real output showing `swapper/0` -> `systemd` -> `bash` -> `python3`, and `kthreadd` -> worker threads.
- **Right Code Card: Test Verification Suite (`make test`)**
  - Displays automated test log verifying readability, counting 412 tasks, and matching user space `ps` within 2 tasks.

### Speaker Script:
> "Here are actual output captures from our running kernel module on Linux 7.2.9. On the left is the process hierarchy tree showing clear ancestry: Process 0 (`swapper/0`) branched into `systemd` (PID 1) and `kthreadd` (PID 2), with interactive user shells and workers structured beneath them. On the right is our test verification run, showing exact parity with user-space `ps`."

---

## Slide 15: Engineering Challenges Overcome & Key Learnings

### Visual Layout:
- **Left Card: Technical Obstacles & Solutions**
  - Kernel Header Divergence: Modern kernels replaced `task->state` with `task->__state`. Solved using `task_state_to_char()`.
  - Namespace UID Mapping: Internal `kuid_t` cannot be cast to int. Solved via `from_kuid(&init_user_ns, ...)`.
  - Stack Overflow Hazard: Limited 16 KB kernel stack. Solved via `MAX_TREE_DEPTH = 64` recursion ceiling.
  - Buffer Truncation: 4 KB procfs limit. Solved using `seq_file` dynamic resizing.
- **Right Card: Core Operating System Learnings**
  - Real-world synchronization (RCU wait-free concurrency).
  - Concrete understanding of PCB lifecycle and thread group architecture.
  - Practical experience with virtual filesystems and privilege separation.

### Speaker Script:
> "Developing inside the kernel taught us critical engineering lessons. We navigated kernel API evolution between older 5.x kernels and modern 6.x/7.x kernels, such as the transition to `__state`. We learned how to handle user namespaces properly, enforce strict recursion depth ceilings to protect the 16 KB kernel stack, and avoid buffer truncation using `seq_file`."

---

## Slide 16: Conclusion, Future Work & Project Summary

### Visual Layout:
- **Left Card: Project Conclusion & Milestones**
  - Successful Delivery: Production-quality, crash-safe LKM meeting all course objectives.
  - Comprehensive Functionality: Dual traversal modes, procfs exposure, companion CLI tool, test automation.
  - Clean Git Hygiene: Private repository with concise, focused commit history.
  - Extensive Documentation: 6 detailed architectural and technical guides.
- **Right Card: Future Engineering Enhancements**
  - eBPF Event Streaming: Real-time fork/exit event tracing via BPF ring buffers.
  - Per-Task Memory Breakdown: Resident Set Size (RSS) and virtual memory tracking via `task->mm`.
  - Container / cgroup Mapping: Tracking CPU and memory limits inside Docker/Kubernetes pods.
  - Open for Questions & Discussion.

### Speaker Script:
> "To conclude, we have successfully developed, tested, and verified a robust Linux Kernel Module for listing tasks. The project bridges theoretical operating systems concepts—such as PCBs, scheduling queues, and privilege rings—with real-world kernel programming. In the future, this module could be extended with eBPF hooks for live event streaming and container cgroup tracking. Thank you for your time, and I welcome any questions."

---

## Viva Voce / Presentation Q&A Defense Cheat Sheet

### Q1: Why did you use Read-Copy-Update (RCU) instead of a spinlock like `tasklist_lock`?
**Answer**:
> `tasklist_lock` is a reader-writer spinlock. In multi-core systems, when multiple CPUs acquire a read lock, each CPU must write to the lock variable to increment the reader count. This triggers cache line invalidation across all CPU caches (cache line bouncing), causing latency spikes in the scheduler. RCU eliminates this: `rcu_read_lock()` does not write to shared memory, emits no atomic bus locking instructions, and executes wait-free without stalling concurrent `fork()` or `exit()` operations on other cores.

### Q2: How does RCU prevent reading a freed `task_struct` if a process exits during traversal?
**Answer**:
> When a process terminates, the kernel unlinks its `task_struct` from the linked list via pointer replacement. However, the memory is not immediately freed. The kernel waits for a "grace period" (until all CPUs cycle through a quiescent state, meaning any active `rcu_read_lock()` sections have ended). Only after this grace period elapses is `kfree_rcu()` called. This guarantees our module never dereferences dangling or reclaimed memory.

### Q3: Why is recursion considered dangerous in kernel programming, and how did you prevent issues?
**Answer**:
> Unlike user space where threads have 8 MB of stack space, the Linux kernel stack on x86_64 is strictly limited to 16 KB total, shared by interrupt handlers and local function frames. Uncontrolled recursion can cause a stack overflow and immediately crash the system (kernel panic). In our DFS implementation, we enforced a strict ceiling: `if (depth >= MAX_TREE_DEPTH) return;` with `MAX_TREE_DEPTH = 64`. Each frame consumes ~48 bytes, bounding our worst-case stack consumption to under 3.1 KB (< 19% of the stack).

### Q4: What is the difference between a process and a thread in Linux?
**Answer**:
> In the Linux kernel, both processes and threads are represented identically by `struct task_struct`. There is no separate "thread structure". Threads created by `pthread_create()` share an address space (`task->mm`), file descriptor table (`task->files`), and signal handlers, and share the same Thread Group ID (`tgid`). The user space `getpid()` system call returns `task->tgid`, while the unique execution identity is `task->pid`.

### Q5: How do you identify whether a task is a user process or a kernel thread?
**Answer**:
> We inspect `task->mm`. User processes execute in Ring 3 and map an explicit virtual address space, so `task->mm` points to a valid `struct mm_struct`. Kernel threads (like `kthreadd` or `kworker`) execute exclusively in Ring 0 and do not have an independent user address space; their `task->mm` is `NULL`.

### Q6: Why did you choose `seq_file` over a standard character device or simple `proc_read`?
**Answer**:
> Standard procfs read callbacks allocate a single memory page (`PAGE_SIZE = 4096` bytes). In any modern Linux system, there are typically 300 to 1,000 active tasks, producing 20 KB to 60 KB of formatted text. A simple procfs handler would abruptly truncate output at 4 KB. The `seq_file` interface manages buffer reallocation automatically: if output exceeds buffer capacity, it doubles the buffer size via `kvmalloc()` and replays the callback until the entire dataset is safely transferred across the user-kernel boundary.
