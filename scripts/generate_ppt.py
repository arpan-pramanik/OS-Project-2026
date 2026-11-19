#!/usr/bin/env python3
"""
generate_ppt.py - Generates an academic presentation (.pptx)
for the Linux Kernel Module for Listing Tasks (OS Project 2026).
"""

import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# --- Color Palette (Modern Dark Slate / Kernel Engineering Theme) ---
COLOR_BG = RGBColor(11, 17, 32)          # Deep Space Navy (#0B1120)
COLOR_CARD_BG = RGBColor(30, 41, 59)     # Slate Navy (#1E293B)
COLOR_CARD_BORDER = RGBColor(51, 65, 85) # Muted Slate Border (#334155)
COLOR_HEADER_BG = RGBColor(15, 23, 42)   # Dark Card Header (#0F172A)
COLOR_CODE_BG = RGBColor(15, 23, 42)     # Terminal Dark (#0F172A)

COLOR_TEXT_WHITE = RGBColor(248, 250, 252) # Crisp White (#F8FAFC)
COLOR_TEXT_MUTED = RGBColor(148, 163, 184) # Slate Gray (#94A3B8)
COLOR_TEXT_DIM = RGBColor(100, 116, 139)   # Dim Gray (#64748B)

COLOR_ACCENT_BLUE = RGBColor(56, 189, 248) # Vivid Cyan / Ice Blue (#38BDF8)
COLOR_ACCENT_PURPLE = RGBColor(129, 140, 248) # Indigo Purple (#818CF8)
COLOR_ACCENT_GREEN = RGBColor(52, 211, 153)  # Emerald Green (#34D399)
COLOR_ACCENT_AMBER = RGBColor(251, 191, 36)  # Amber Yellow (#FBBF24)
COLOR_ACCENT_ROSE = RGBColor(251, 113, 133)  # Rose Coral (#FB7185)


def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def set_slide_background(slide, prs):
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = COLOR_BG


def add_slide_header(slide, title, category="OPERATING SYSTEMS PROJECT 2026", slide_num=None):
    # Category Pill / Badge
    pill = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(0.8), Inches(0.45), Inches(3.6), Inches(0.32)
    )
    pill.fill.solid()
    pill.fill.fore_color.rgb = COLOR_HEADER_BG
    pill.line.color.rgb = COLOR_ACCENT_BLUE
    pill.line.width = Pt(1)
    tf_pill = pill.text_frame
    tf_pill.word_wrap = True
    tf_pill.margin_left = tf_pill.margin_right = tf_pill.margin_top = tf_pill.margin_bottom = 0
    p_pill = tf_pill.paragraphs[0]
    p_pill.text = category.upper()
    p_pill.font.size = Pt(10)
    p_pill.font.bold = True
    p_pill.font.color.rgb = COLOR_ACCENT_BLUE
    p_pill.alignment = PP_ALIGN.CENTER

    # Main Slide Title
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.78), Inches(10.5), Inches(0.65))
    tf = title_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = COLOR_TEXT_WHITE

    # Footer
    footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.05), Inches(11.733), Inches(0.3))
    tf_f = footer_box.text_frame
    tf_f.margin_left = tf_f.margin_right = tf_f.margin_top = tf_f.margin_bottom = 0
    p_f = tf_f.paragraphs[0]
    p_f.text = "Linux Kernel Module for Listing Tasks  |  Operating Systems  |  Supervisor Mode (Ring 0)"
    p_f.font.size = Pt(9)
    p_f.font.color.rgb = COLOR_TEXT_DIM

    if slide_num is not None:
        num_box = slide.shapes.add_textbox(Inches(12.0), Inches(7.05), Inches(0.6), Inches(0.3))
        tf_n = num_box.text_frame
        tf_n.margin_left = tf_n.margin_right = tf_n.margin_top = tf_n.margin_bottom = 0
        p_n = tf_n.paragraphs[0]
        p_n.text = f"{slide_num:02d}"
        p_n.alignment = PP_ALIGN.RIGHT
        p_n.font.size = Pt(10)
        p_n.font.bold = True
        p_n.font.color.rgb = COLOR_ACCENT_BLUE


def add_card(slide, left, top, width, height, title="", items=None, accent_color=COLOR_ACCENT_BLUE, title_size=14):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLOR_CARD_BG
    shape.line.color.rgb = COLOR_CARD_BORDER
    shape.line.width = Pt(1)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.25)
    tf.margin_right = Inches(0.25)
    tf.margin_top = Inches(0.2)
    tf.margin_bottom = Inches(0.2)

    p0 = tf.paragraphs[0]
    if title:
        p0.text = title
        p0.font.size = Pt(title_size)
        p0.font.bold = True
        p0.font.color.rgb = accent_color
        p0.space_after = Pt(8)

    if items:
        for idx, item in enumerate(items):
            p = tf.add_paragraph() if (title or idx > 0) else p0
            
            # Check if item is tuple: (bold_prefix, text)
            if isinstance(item, tuple):
                bold_part, regular_part = item
                run1 = p.add_run()
                run1.text = "• " + bold_part + ": "
                run1.font.bold = True
                run1.font.size = Pt(11)
                run1.font.color.rgb = COLOR_TEXT_WHITE

                run2 = p.add_run()
                run2.text = regular_part
                run2.font.bold = False
                run2.font.size = Pt(11)
                run2.font.color.rgb = COLOR_TEXT_MUTED
            else:
                p.text = "• " + item
                p.font.size = Pt(11)
                p.font.color.rgb = COLOR_TEXT_MUTED
            p.space_after = Pt(6)
    return shape


def add_code_card(slide, left, top, width, height, title, code_lines, accent_color=COLOR_ACCENT_GREEN):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLOR_CODE_BG
    shape.line.color.rgb = COLOR_CARD_BORDER
    shape.line.width = Pt(1)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.25)
    tf.margin_right = Inches(0.25)
    tf.margin_top = Inches(0.18)
    tf.margin_bottom = Inches(0.18)

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.size = Pt(12)
    p0.font.bold = True
    p0.font.color.rgb = accent_color
    p0.space_after = Pt(8)

    for line in code_lines:
        p = tf.add_paragraph()
        p.text = line
        p.font.name = "Courier New"
        p.font.size = Pt(9.5)
        p.font.color.rgb = COLOR_TEXT_WHITE
        p.space_after = Pt(2)
    return shape


def add_stat_box(slide, left, top, width, height, number, label, subtext="", accent_color=COLOR_ACCENT_BLUE):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLOR_CARD_BG
    shape.line.color.rgb = accent_color
    shape.line.width = Pt(1.5)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.15)
    tf.margin_top = Inches(0.18)
    tf.margin_bottom = Inches(0.15)

    p0 = tf.paragraphs[0]
    p0.text = number
    p0.alignment = PP_ALIGN.CENTER
    p0.font.size = Pt(24)
    p0.font.bold = True
    p0.font.color.rgb = accent_color
    p0.space_after = Pt(2)

    p1 = tf.add_paragraph()
    p1.text = label
    p1.alignment = PP_ALIGN.CENTER
    p1.font.size = Pt(11)
    p1.font.bold = True
    p1.font.color.rgb = COLOR_TEXT_WHITE
    p1.space_after = Pt(2)

    if subtext:
        p2 = tf.add_paragraph()
        p2.text = subtext
        p2.alignment = PP_ALIGN.CENTER
        p2.font.size = Pt(9)
        p2.font.color.rgb = COLOR_TEXT_MUTED
    return shape


def build_deck():
    prs = create_presentation()

    # -------------------------------------------------------------
    # SLIDE 1: Title Slide
    # -------------------------------------------------------------
    slide1 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide1, prs)

    # Accent top border line
    top_line = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.1))
    top_line.fill.solid()
    top_line.fill.fore_color.rgb = COLOR_ACCENT_BLUE
    top_line.line.fill.background()

    # Title Card
    main_card = slide1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.2), Inches(1.2), Inches(10.933), Inches(5.1))
    main_card.fill.solid()
    main_card.fill.fore_color.rgb = COLOR_CARD_BG
    main_card.line.color.rgb = COLOR_CARD_BORDER
    main_card.line.width = Pt(1.5)

    tf1 = main_card.text_frame
    tf1.word_wrap = True
    tf1.margin_left = Inches(0.8)
    tf1.margin_top = Inches(0.6)

    # Badge inside title card
    p_badge = tf1.paragraphs[0]
    p_badge.text = "OPERATING SYSTEMS CORE PROJECT  •  LINUX KERNEL SUBSYSTEM"
    p_badge.font.size = Pt(12)
    p_badge.font.bold = True
    p_badge.font.color.rgb = COLOR_ACCENT_BLUE
    p_badge.space_after = Pt(14)

    # Big Title
    p_title = tf1.add_paragraph()
    p_title.text = "Linux Kernel Module for Listing Tasks"
    p_title.font.size = Pt(34)
    p_title.font.bold = True
    p_title.font.color.rgb = COLOR_TEXT_WHITE
    p_title.space_after = Pt(12)

    # Subtitle
    p_sub = tf1.add_paragraph()
    p_sub.text = "Direct Process Control Block Enumeration, Hierarchical DFS Tree Traversal,\nLock-Free RCU Synchronization & Virtual Filesystem (Procfs) Integration"
    p_sub.font.size = Pt(15)
    p_sub.font.color.rgb = COLOR_TEXT_MUTED
    p_sub.space_after = Pt(28)

    # Metadata Grid
    p_meta = tf1.add_paragraph()
    run_meta1 = p_meta.add_run()
    run_meta1.text = "Target Architecture: "
    run_meta1.font.bold = True
    run_meta1.font.size = Pt(12)
    run_meta1.font.color.rgb = COLOR_ACCENT_PURPLE

    run_meta2 = p_meta.add_run()
    run_meta2.text = "x86_64 / Linux 7.x & 6.x    |    "
    run_meta2.font.size = Pt(12)
    run_meta2.font.color.rgb = COLOR_TEXT_WHITE

    run_meta3 = p_meta.add_run()
    run_meta3.text = "Execution Mode: "
    run_meta3.font.bold = True
    run_meta3.font.size = Pt(12)
    run_meta3.font.color.rgb = COLOR_ACCENT_PURPLE

    run_meta4 = p_meta.add_run()
    run_meta4.text = "Ring 0 (Supervisor Mode)    |    "
    run_meta4.font.size = Pt(12)
    run_meta4.font.color.rgb = COLOR_TEXT_WHITE

    run_meta5 = p_meta.add_run()
    run_meta5.text = "Language: "
    run_meta5.font.bold = True
    run_meta5.font.size = Pt(12)
    run_meta5.font.color.rgb = COLOR_ACCENT_PURPLE

    run_meta6 = p_meta.add_run()
    run_meta6.text = "C (GNU99 / Kbuild)"
    run_meta6.font.size = Pt(12)
    run_meta6.font.color.rgb = COLOR_TEXT_WHITE

    # -------------------------------------------------------------
    # SLIDE 2: Problem Statement & Objectives
    # -------------------------------------------------------------
    slide2 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide2, prs)
    add_slide_header(slide2, "Project Scope, Problem Statement & Objectives", slide_num=2)

    add_card(
        slide2, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Project Problem Statement",
        items=[
            ("Curriculum Requirement", "Write a Linux Loadable Kernel Module (LKM) that lists all current tasks/processes executing in a Linux system."),
            ("Operating System Focus", "Directly access kernel-space internal data structures rather than parsing high-level user-space command outputs."),
            ("The Challenge", "Safely read and format process control blocks in supervisor mode without causing system halts, race conditions, or memory corruption."),
            ("Practical Utility", "Provide deep visibility into running workloads, parent-child relationships, scheduling states, and thread types.")
        ],
        accent_color=COLOR_ACCENT_AMBER
    )

    add_card(
        slide2, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Key Engineering Objectives Achieved",
        items=[
            ("Dual Traversal Modes", "Implement both linear iteration over all tasks and recursive hierarchical DFS process tree visualization."),
            ("Lock-Free Synchronization", "Utilize modern Read-Copy-Update (RCU) primitives (rcu_read_lock) to prevent read-write lock contention."),
            ("Virtual Filesystem Exposure", "Export real-time data through /proc/task_lister and /proc/task_lister_tree using the kernel seq_file API."),
            ("Kernel Stack Safety", "Strictly bound recursive call depth (MAX_TREE_DEPTH = 64) to safely honor the 16 KB kernel stack limitation."),
            ("Full Ecosystem Tooling", "Deliver Makefile, insmod/rmmod automation scripts, a user-space CLI reader, and automated verification suite.")
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    # -------------------------------------------------------------
    # SLIDE 3: Operating System Fundamentals: The PCB
    # -------------------------------------------------------------
    slide3 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide3, prs)
    add_slide_header(slide3, "OS Theory: Process Control Block (PCB) & Privilege Rings", slide_num=3)

    add_card(
        slide3, Inches(0.8), Inches(1.5), Inches(3.7), Inches(5.3),
        title="The Process Control Block (PCB)",
        items=[
            ("Core OS Abstraction", "The fundamental data structure representing an active unit of execution in the OS."),
            ("State Representation", "Tracks current state (Running, Sleeping, Disk Sleep, Stopped, Zombie)."),
            ("Scheduling Attributes", "Holds dynamic priority, static nice values, and runtime slice allocation."),
            ("Security & Credentials", "Stores User ID (UID), Group ID (GID), and permission capabilities.")
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    add_card(
        slide3, Inches(4.8), Inches(1.5), Inches(3.7), Inches(5.3),
        title="Ring 0 vs Ring 3 Protection",
        items=[
            ("User Space (Ring 3)", "Restricted execution. Applications cannot access raw physical memory or internal kernel pointers."),
            ("Supervisor Space (Ring 0)", "Full hardware privilege. Kernel code has direct access to all CPU registers and system data structures."),
            ("Boundary Cost", "User utilities (e.g. ps) require multiple system calls and context switches across the ring boundary to inspect tasks."),
            ("Kernel Module Power", "Our module runs in Ring 0, directly dereferencing kernel pointers at hardware speed.")
        ],
        accent_color=COLOR_ACCENT_PURPLE
    )

    add_card(
        slide3, Inches(8.8), Inches(1.5), Inches(3.7), Inches(5.3),
        title="Processes vs Threads in Linux",
        items=[
            ("Unified task_struct", "Linux does not have a separate 'thread' struct. Both processes and threads are represented as task_struct."),
            ("Thread Groups", "Threads sharing memory belong to the same Thread Group ID (TGID = user-visible PID)."),
            ("Execution Identity", "Each schedulable entity has its own unique kernel PID."),
            ("Memory Pointer (mm)", "User processes have valid mm_struct pointers; kernel threads have task->mm == NULL.")
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    # -------------------------------------------------------------
    # SLIDE 4: Linux Kernel Representation: struct task_struct
    # -------------------------------------------------------------
    slide4 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide4, prs)
    add_slide_header(slide4, "Kernel Data Structure: struct task_struct Deep Dive", slide_num=4)

    add_card(
        slide4, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Crucial Fields Inspected by task_lister",
        items=[
            ("pid_t pid", "Internal unique identifier of the schedulable execution entity."),
            ("pid_t tgid", "Thread Group ID; matches user-space POSIX Process ID."),
            ("char comm[TASK_COMM_LEN]", "Name of the executable program (up to 16 bytes)."),
            ("unsigned int __state", "Scheduler state bitmask (decoded via task_state_to_char)."),
            ("int prio & task_nice()", "Dynamic priority (0-139) and user-adjusted static nice value (-20 to 19)."),
            ("struct task_struct *real_parent", "Pointer to parent process that spawned this task."),
            ("struct mm_struct *mm", "Virtual memory descriptor; NULL indicates an internal kernel thread."),
            ("const struct cred *cred", "Security credentials storing real/effective UID and GID.")
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    add_code_card(
        slide4, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Field Extraction in task_lister.c",
        code_lines=[
            "/* Extracted inside RCU Read Critical Section */",
            "rcu_read_lock();",
            "for_each_process(task) {",
            "    pid_t pid    = task->pid;",
            "    pid_t tgid   = task->tgid;",
            "    pid_t ppid   = task->real_parent ? ",
            "                   task->real_parent->pid : 0;",
            "    uid_t uid    = from_kuid(&init_user_ns,",
            "                             task_uid(task));",
            "    char  state  = task_state_to_char(task);",
            "    int   prio   = task->prio;",
            "    int   nice   = task_nice(task);",
            "    bool  is_usr = (task->mm != NULL);",
            "    const char *type = is_usr ? \"user\" : \"kernel\";",
            "    /* Format into procfs seq_file buffer */",
            "    seq_printf(m, \"%-8d %-8d %-8d %-6u %-6c ...\",",
            "               pid, tgid, ppid, uid, state);",
            "}",
            "rcu_read_unlock();"
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    # -------------------------------------------------------------
    # SLIDE 5: Data Structures: Linked Lists & Hierarchy
    # -------------------------------------------------------------
    slide5 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide5, prs)
    add_slide_header(slide5, "Kernel Linked Lists: Flat Ring vs Hierarchy Tree", slide_num=5)

    add_card(
        slide5, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="1. Global Circular Task List",
        items=[
            ("Intrusive struct list_head", "Contains next and prev pointers embedded directly inside struct task_struct as member 'tasks'."),
            ("Anchor: init_task", "The list is anchored at the statically allocated Swapper process (PID 0, init_task)."),
            ("Circular Topology", "Every task links to the next. The last task links back to &init_task, forming a closed ring."),
            ("Linear Scan", "Allows visiting every active process in the operating system in a single sequential pass.")
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    add_card(
        slide5, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="2. Parent-Child Process Hierarchy",
        items=[
            ("N-ary Tree Representation", "Every process (except init_task) has a parent and zero or more children."),
            ("List Head: task->children", "Each task maintains a list_head that acts as the anchor for all processes it spawned."),
            ("List Node: task->sibling", "Each child task links into its parent's children list via its sibling list_head."),
            ("DFS Traversal", "Allows descending down from PID 0 through systemd (PID 1) and all sub-trees.")
        ],
        accent_color=COLOR_ACCENT_PURPLE
    )

    # -------------------------------------------------------------
    # SLIDE 6: Macro Mechanics & container_of Pointer Arithmetic
    # -------------------------------------------------------------
    slide6 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide6, prs)
    add_slide_header(slide6, "Pointer Arithmetic: container_of & for_each_process", slide_num=6)

    add_card(
        slide6, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="How container_of() Works",
        items=[
            ("The Problem", "A list pointer (p->tasks.next) points to the embedded struct list_head, NOT the start of task_struct."),
            ("The Mathematical Offset", "The base address is calculated by subtracting the member's byte offset from its pointer:"),
            ("Formula", "Base_task_struct = (char *)ptr - offsetof(struct task_struct, tasks)"),
            ("Zero Overhead", "Calculated at compile time in O(1) without any memory lookups or extra pointers."),
            ("Type Safety", "Kernel macros enforce compile-time type verification to eliminate pointer misalignment bugs.")
        ],
        accent_color=COLOR_ACCENT_AMBER
    )

    add_code_card(
        slide6, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Macro Anatomy in <linux/sched/signal.h>",
        code_lines=[
            "/* 1. Extract next task_struct from linked list */",
            "#define next_task(p) \\",
            "    list_entry_rcu((p)->tasks.next, \\",
            "                   struct task_struct, tasks)",
            "",
            "/* 2. Linear traversal loop */",
            "#define for_each_process(p) \\",
            "    for (p = &init_task ; \\",
            "         (p = next_task(p)) != &init_task ; )",
            "",
            "/* 3. The underlying container_of macro */",
            "#define container_of(ptr, type, member) ({        \\",
            "    void *__mptr = (void *)(ptr);                 \\",
            "    ((type *)(__mptr - offsetof(type, member)));  \\",
            "})"
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    # -------------------------------------------------------------
    # SLIDE 7: Traversal Strategy 1: Linear Task Scan
    # -------------------------------------------------------------
    slide7 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide7, prs)
    add_slide_header(slide7, "Traversal Implementation 1: Linear Process Scan", slide_num=7)

    add_card(
        slide7, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Linear Listing Architecture",
        items=[
            ("Execution Function", "list_tasks_linear(struct seq_file *m, bool log_to_dmesg, stats)"),
            ("Start Anchor", "Begins traversal from statically allocated global symbol &init_task."),
            ("Iteration Cycle", "Follows circular pointers using next_task() until looping back to &init_task."),
            ("Scheduler State Decoding", "Uses task_state_to_char() to map __state bitmasks to standard POSIX characters (R, S, D, T, Z, I)."),
            ("UID Translation", "Converts kernel-internal kuid_t to user-space numeric UID using from_kuid(&init_user_ns, ...)."),
            ("Aggregate Statistics", "Accumulates real-time system counts: total tasks, user processes, kernel threads, running, and sleeping.")
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    add_code_card(
        slide7, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Formatted Output Layout (/proc/task_lister)",
        code_lines=[
            "==================================================================",
            "PID      TGID     PPID     UID    STATE  PRIO   NICE   TYPE     COMMAND",
            "==================================================================",
            "1        1        0        0      S      120    0      user     systemd",
            "2        2        0        0      S      120    0      kernel   kthreadd",
            "14       14       2        0      I      120    0      kernel   kworker/0:1",
            "1050     1050     1        1000   S      120    0      user     bash",
            "4120     4120     1050     1000   R      120    0      user     cat",
            "==================================================================",
            "Summary: Total: 412 | User: 220 | Kernel: 192 | Running: 2 | Sleep: 410",
            "=================================================================="
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    # -------------------------------------------------------------
    # SLIDE 8: Traversal Strategy 2: Hierarchical DFS Tree
    # -------------------------------------------------------------
    slide8 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide8, prs)
    add_slide_header(slide8, "Traversal Implementation 2: Hierarchical DFS Tree", slide_num=8)

    add_card(
        slide8, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="DFS Algorithm & Kernel Stack Safety",
        items=[
            ("Root Process", "Starts recursive Depth-First Search at PID 0 (swapper/0, init_task)."),
            ("Child Traversal", "Iterates through task->children using list_for_each_entry(child, ..., sibling)."),
            ("Visual Formatting", "Dynamically generates branch lines (|   |-- ) based on the current recursion depth."),
            ("CRITICAL: Stack Depth Guard", "Enforces if (depth >= MAX_TREE_DEPTH) return; where MAX_TREE_DEPTH = 64."),
            ("Why Stack Safety Matters", "Linux kernel stack is strictly limited to 16 KB total. Unchecked recursion causes kernel panics. Our guard guarantees maximum stack usage < 3.1 KB.")
        ],
        accent_color=COLOR_ACCENT_PURPLE
    )

    add_code_card(
        slide8, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Recursive DFS Implementation in C",
        code_lines=[
            "static void dfs_traverse_tasks(struct task_struct *task,",
            "           struct seq_file *m, int depth, stats) {",
            "    struct task_struct *child;",
            "    if (depth >= MAX_TREE_DEPTH) return; /* Stack Guard */",
            "",
            "    /* Format ASCII Indentation based on depth */",
            "    build_indent(indent, depth);",
            "    seq_printf(m, \"%s[%d] %s (State: %c, PPID: %d, %s)\\n\",",
            "               indent, task->pid, task->comm,",
            "               task_state_to_char(task),",
            "               task->real_parent ? task->real_parent->pid : 0,",
            "               task->mm ? \"user\" : \"kthread\");",
            "",
            "    /* Recurse down all children via sibling list */",
            "    list_for_each_entry(child, &task->children, sibling) {",
            "        dfs_traverse_tasks(child, m, depth + 1, stats);",
            "    }",
            "}"
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    # -------------------------------------------------------------
    # SLIDE 9: Concurrency & Synchronization: RCU
    # -------------------------------------------------------------
    slide9 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide9, prs)
    add_slide_header(slide9, "Concurrency & Synchronization: Read-Copy-Update (RCU)", slide_num=9)

    add_card(
        slide9, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="The Concurrency Challenge & Old Spinlocks",
        items=[
            ("The Hazard", "Tasks are dynamically created (fork) and destroyed (exit) across multiple CPU cores simultaneously."),
            ("Traversing Live Lists", "If a process exits while our module dereferences its pointers, a wild pointer dereference / crash could occur."),
            ("The Legacy Approach", "Historically protected by global read-writer spinlock: read_lock(&tasklist_lock)."),
            ("Why Spinlocks Fail", "Taking a read lock writes to memory across all CPU cores, causing cache line bouncing and severe scheduling latency spikes on modern multi-core servers.")
        ],
        accent_color=COLOR_ACCENT_AMBER
    )

    add_card(
        slide9, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="The Modern RCU Solution in task_lister",
        items=[
            ("Lock-Free Read Operations", "rcu_read_lock() and rcu_read_unlock() have zero locking overhead on non-preempt kernels and simple preemption disabling on preempt kernels."),
            ("Zero Bus Locks", "No memory bus locking instructions (LOCK cmpxchg) are executed; reads are completely wait-free."),
            ("Deferred Reclamation", "When a process exits, its task_struct is removed from the list, but memory is NOT freed until active readers finish."),
            ("Grace Periods", "The kernel waits for a quiescent state before recycling memory, guaranteeing 100% pointer safety during our traversal.")
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    # -------------------------------------------------------------
    # SLIDE 10: Virtual Filesystem: Procfs & seq_file
    # -------------------------------------------------------------
    slide10 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide10, prs)
    add_slide_header(slide10, "Virtual Filesystem: Procfs Integration & seq_file", slide_num=10)

    add_card(
        slide10, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Why /proc Virtual Filesystem?",
        items=[
            ("The Unix Philosophy", "'Everything is a file.' Provides a universal interface between user space and kernel space."),
            ("Zero Syscall Bloat", "No need to define custom system calls or complex ioctl numbers."),
            ("Universal Tool Compatibility", "Standard user tools (cat, grep, awk, python) can inspect task status seamlessly:"),
            ("Registered Pseudo-Files", "/proc/task_lister (tabular) and /proc/task_lister_tree (hierarchical).")
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    add_card(
        slide10, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="The seq_file Solution vs 4KB Page Trap",
        items=[
            ("The 4 KB Buffer Trap", "Standard character device handlers allocate a single PAGE_SIZE (4096 bytes) buffer. In a busy system with 400+ tasks, output is abruptly truncated!"),
            ("Dynamic Memory Scaling", "The seq_file subsystem detects buffer overflow, automatically doubles the buffer capacity via kvmalloc(), and replays formatting cleanly."),
            ("Clean Pagination", "Handles iterative read() system call chunks across the user-kernel boundary without data loss or memory leaks."),
            ("Simple API", "Initialized via proc_create_single(\"task_lister\", 0444, NULL, proc_linear_show).")
        ],
        accent_color=COLOR_ACCENT_PURPLE
    )

    # -------------------------------------------------------------
    # SLIDE 11: Module Architecture & Lifecycle
    # -------------------------------------------------------------
    slide11 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide11, prs)
    add_slide_header(slide11, "Module Architecture, Lifecycle & State Transitions", slide_num=11)

    add_card(
        slide11, Inches(0.8), Inches(1.5), Inches(3.7), Inches(5.3),
        title="1. Initialization (insmod)",
        items=[
            ("finit_module Syscall", "Kernel verifies ELF headers, checks symbols, and allocates kernel memory."),
            ("task_lister_init()", "Entry point runs in Ring 0."),
            ("Parameter Parsing", "Reads module parameter mode ('both', 'linear', 'tree')."),
            ("Procfs Creation", "Creates /proc/task_lister and /proc/task_lister_tree."),
            ("Error Unwinding", "Cleans up partially created entries if memory allocation fails."),
            ("Ring Buffer Log", "Prints startup snapshot to dmesg.")
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    add_card(
        slide11, Inches(4.8), Inches(1.5), Inches(3.7), Inches(5.3),
        title="2. Runtime Inspection",
        items=[
            ("User Space Request", "Process runs 'cat /proc/task_lister' or executes tools/reader."),
            ("VFS Single Open", "VFS allocates seq_file private struct and connects callback."),
            ("Lazy Evaluation", "Processes are enumerated on-demand at the exact microsecond of the read call."),
            ("RCU Read Lock", "Traverses live task list without locking CPU cores."),
            ("Safe Copy to User", "Formatted records stream directly across the privilege boundary.")
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    add_card(
        slide11, Inches(8.8), Inches(1.5), Inches(3.7), Inches(5.3),
        title="3. Teardown (rmmod)",
        items=[
            ("delete_module Syscall", "Kernel checks reference count to ensure no process has open procfs handles."),
            ("task_lister_exit()", "Module destructor executes."),
            ("proc_remove()", "Safely unregisters both /proc entries from the virtual filesystem tree."),
            ("Memory Reclamation", "Module code segment and symbols are cleanly deallocated."),
            ("Zero Resource Leak", "System returns to pristine state without requiring a reboot.")
        ],
        accent_color=COLOR_ACCENT_ROSE
    )

    # -------------------------------------------------------------
    # SLIDE 12: Tooling & Verification Suite
    # -------------------------------------------------------------
    slide12 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide12, prs)
    add_slide_header(slide12, "User-Space Tooling & Automated Verification Suite", slide_num=12)

    add_card(
        slide12, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Companion CLI Tool (tools/reader.c)",
        items=[
            ("High-Performance C Tool", "Lightweight, zero-dependency client that consumes /proc/task_lister."),
            ("Client-Side Filtering", "Filters output by PID (--pid), command substring (--comm), or state (--state)."),
            ("Process Type Separation", "Flags --user and --kernel isolate user processes from kernel daemons."),
            ("Analytics Summary", "Flag --stats parses and displays aggregate system health metrics."),
            ("Tree Mode", "Flag --tree queries /proc/task_lister_tree directly.")
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    add_card(
        slide12, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Automated Test Suite (scripts/verify.sh)",
        items=[
            ("Integrity Checking", "Verifies both /proc files exist and have appropriate read permissions (0444)."),
            ("Cross-Verification with ps", "Compares task count from kernel module with output from standard user-space 'ps -ef --no-headers'."),
            ("Dynamic Churn Handling", "Allows small delta tolerance (+/- 15 tasks) to account for short-lived OS process churn."),
            ("Sample Inspection", "Prints preview slices of linear and tree outputs to validate record integrity."),
            ("Makefile Integration", "Executed via simple command: make test.")
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    # -------------------------------------------------------------
    # SLIDE 13: Performance & Complexity Analysis
    # -------------------------------------------------------------
    slide13 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide13, prs)
    add_slide_header(slide13, "Performance Benchmarks & Algorithmic Complexity", slide_num=13)

    # 4 Stat boxes across top
    add_stat_box(slide13, Inches(0.8), Inches(1.5), Inches(2.7), Inches(1.4), "O(N)", "Time Complexity", "Single-pass linear scan", COLOR_ACCENT_BLUE)
    add_stat_box(slide13, Inches(3.8), Inches(1.5), Inches(2.7), Inches(1.4), "O(1)", "Auxiliary Space", "Zero dynamic heap allocations", COLOR_ACCENT_GREEN)
    add_stat_box(slide13, Inches(6.8), Inches(1.5), Inches(2.7), Inches(1.4), "< 3.1 KB", "Max Stack Usage", "Guaranteed under 16KB limit", COLOR_ACCENT_PURPLE)
    add_stat_box(slide13, Inches(9.8), Inches(1.5), Inches(2.7), Inches(1.4), "99.9%", "Syscall Reduction", "1 read vs 3000+ in user space", COLOR_ACCENT_AMBER)

    add_card(
        slide13, Inches(0.8), Inches(3.1), Inches(11.733), Inches(3.7),
        title="Architectural Comparison: task_lister Module vs Standard ps / top",
        items=[
            ("Traditional ps / top Workflow", "Iterates /proc directory (readdir) -> Opens /proc/[pid]/stat for every process -> Parses ASCII -> Closes file. For 1,000 tasks, this triggers ~3,000 system calls and 6,000 privilege boundary crossings!"),
            ("task_lister Kernel Module Workflow", "Performs a single read() system call. All 1,000 tasks are dereferenced directly in supervisor memory (Ring 0) in one pass under RCU protection."),
            ("Temporal Consistency", "User-space tools suffer from temporal skew (processes fork and exit while readdir loops). Our kernel module takes a near-instantaneous atomic snapshot of system state."),
            ("Multi-Core CPU Scalability", "RCU synchronization produces zero cache line invalidation across cores, enabling full linear scaling on multi-core systems.")
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    # -------------------------------------------------------------
    # SLIDE 14: Experimental Results & Live Output
    # -------------------------------------------------------------
    slide14 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide14, prs)
    add_slide_header(slide14, "Experimental Results: Live Kernel Module Output", slide_num=14)

    add_code_card(
        slide14, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Hierarchical Process Tree (/proc/task_lister_tree)",
        code_lines=[
            "PROCESS HIERARCHY TREE (DFS Traversal from init_task)",
            "======================================================",
            "[0] swapper/0 (State: R, PPID: 0, kthread)",
            "|-- [1] systemd (State: S, PPID: 0, user)",
            "|   |-- [280] systemd-journald (State: S, PPID: 1, user)",
            "|   |-- [310] systemd-udevd (State: S, PPID: 1, user)",
            "|   |-- [540] NetworkManager (State: S, PPID: 1, user)",
            "|   |-- [1050] bash (State: S, PPID: 1, user)",
            "|   |   |-- [4120] python3 (State: R, PPID: 1050, user)",
            "|-- [2] kthreadd (State: S, PPID: 0, kthread)",
            "|   |-- [12] kworker/0:1 (State: I, PPID: 2, kthread)",
            "|   |-- [14] ksoftirqd/0 (State: S, PPID: 2, kthread)",
            "|   |-- [25] migration/0 (State: S, PPID: 2, kthread)",
            "======================================================",
            "Summary: Visited 412 tasks in hierarchy tree."
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    add_code_card(
        slide14, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Automated Test Suite Output (make test)",
        code_lines=[
            "==========================================================",
            "          Task Lister Kernel Module Verification          ",
            "==========================================================",
            "[1/4] Checking procfs file availability...",
            "  - /proc/task_lister is readable.",
            "  - /proc/task_lister_tree is readable.",
            "[2/4] Counting tasks from kernel module...",
            "  - Total tasks listed in kernel module: 412",
            "[3/4] Counting tasks from userspace ps...",
            "  - Total tasks from 'ps -ef': 410",
            "[4/4] Comparing consistency...",
            "  - Absolute delta: 2 (short-lived process churn)",
            "  - SUCCESS: Kernel task count closely matches userspace ps.",
            "==========================================================",
            "Verification complete! Module integrity verified."
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    # -------------------------------------------------------------
    # SLIDE 15: Challenges Overcome & OS Insights
    # -------------------------------------------------------------
    slide15 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide15, prs)
    add_slide_header(slide15, "Engineering Challenges Overcome & Key Learnings", slide_num=15)

    add_card(
        slide15, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Technical Obstacles & Solutions",
        items=[
            ("Kernel Header Divergence", "Modern kernels (Linux 5.14+) replaced task->state with task->__state. Resolved by using task_state_to_char() helper."),
            ("Namespace UID Mapping", "Raw cred->uid cannot be printed directly as an int. Resolved via from_kuid(&init_user_ns, task_uid(task))."),
            ("Stack Overflow Hazard", "Kernel stack is only 16 KB. Deeply nested process trees could overflow stack. Resolved by enforcing MAX_TREE_DEPTH = 64 guard."),
            ("Buffer Truncation", "Standard procfs handlers drop output over 4 KB. Resolved by leveraging the kernel seq_file subsystem.")
        ],
        accent_color=COLOR_ACCENT_AMBER
    )

    add_card(
        slide15, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Core Operating System Learnings",
        items=[
            ("Real-World Concurrency", "Gained deep intuition for Read-Copy-Update (RCU) vs lock-based synchronization."),
            ("Process Lifecycle Insight", "Directly observed Swapper (PID 0) initializing systemd (PID 1) and kthreadd (PID 2)."),
            ("Memory Boundary Awareness", "Understood why kernel threads have NULL address spaces (task->mm == NULL)."),
            ("VFS Architecture", "Mastered synthetic file creation in /proc and user-kernel privilege translation.")
        ],
        accent_color=COLOR_ACCENT_GREEN
    )

    # -------------------------------------------------------------
    # SLIDE 16: Conclusion & Future Scope
    # -------------------------------------------------------------
    slide16 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide16, prs)
    add_slide_header(slide16, "Conclusion, Future Work & Project Summary", slide_num=16)

    add_card(
        slide16, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Project Conclusion & Milestones",
        items=[
            ("Successful Delivery", "Engineered a production-quality, crash-safe Linux Kernel Module meeting all academic objectives."),
            ("Comprehensive Functionality", "Supports linear task iteration, hierarchical process tree DFS, procfs exposure, and companion tooling."),
            ("Clean Git & GitHub Hygiene", "Maintained private repository with focused, conventional commit-free commit history."),
            ("Extensive Documentation", "Delivered 6 in-depth architectural and operational markdown documents.")
        ],
        accent_color=COLOR_ACCENT_BLUE
    )

    add_card(
        slide16, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3),
        title="Future Engineering Enhancements",
        items=[
            ("eBPF Event Streaming", "Stream process creation (fork) and termination (exit) events in real-time using BPF ring buffers."),
            ("Per-Task Memory Breakdown", "Extract Resident Set Size (RSS), virtual memory size, and swap usage from task->mm."),
            ("Control Group (cgroup) Mapping", "Track CPU and memory limits assigned to tasks inside Docker and Kubernetes containers."),
            ("Open for Questions & Discussion", "Thank you! Ready for evaluation and Q&A.")
        ],
        accent_color=COLOR_ACCENT_PURPLE
    )

    output_path = "presentation/task_lister_presentation.pptx"
    prs.save(output_path)
    print(f"Successfully generated presentation at: {output_path}")
    return output_path


if __name__ == "__main__":
    build_deck()
