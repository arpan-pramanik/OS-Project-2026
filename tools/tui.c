/**
 * tui.c - Modern Interactive Terminal User Interface for task_lister kernel module
 *
 * Provides real-time dashboard monitoring, sorting, searching, view switching
 * (flat table vs hierarchical tree), and process inspection.
 */

#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <unistd.h>
#include <ctype.h>
#include <time.h>
#include <ncurses.h>

#define PROC_LINEAR "/proc/task_lister"
#define PROC_TREE   "/proc/task_lister_tree"

#define PAIR_HEADER     1
#define PAIR_STAT_BOX   2
#define PAIR_RUNNING    3
#define PAIR_SLEEPING   4
#define PAIR_DISK_SLEEP 5
#define PAIR_ZOMBIE     6
#define PAIR_HIGHLIGHT  7
#define PAIR_FOOTER     8
#define PAIR_TREE       9
#define PAIR_TITLE      10
#define PAIR_DIM        11

typedef enum {
	VIEW_TABLE = 0,
	VIEW_TREE  = 1
} view_mode_t;

typedef enum {
	SORT_PID = 0,
	SORT_PPID,
	SORT_PRIO,
	SORT_STATE,
	SORT_COMM
} sort_mode_t;

struct task_entry {
	int pid;
	int tgid;
	int ppid;
	unsigned int uid;
	char state;
	int prio;
	int nice;
	char type[16];
	char comm[64];
};

struct task_dataset {
	struct task_entry *items;
	int count;
	int capacity;
	int total;
	int user_count;
	int kernel_count;
	int running;
	int sleeping;
	int disk_sleep;
	int stopped;
	int zombie;
};

struct tree_dataset {
	char **lines;
	int count;
	int capacity;
};

static struct task_dataset g_tasks = { 0 };
static struct tree_dataset g_tree  = { 0 };

static view_mode_t g_view = VIEW_TABLE;
static sort_mode_t g_sort = SORT_PID;
static bool g_sort_asc = true;
static int g_type_filter = 0; /* 0: all, 1: user only, 2: kernel only */
static char g_search[64] = { 0 };
static bool g_search_mode = false;
static int g_selected = 0;
static int g_scroll_offset = 0;
static bool g_paused = false;

static void free_tasks(struct task_dataset *d)
{
	if (d->items) {
		free(d->items);
		d->items = NULL;
	}
	d->count = 0;
	d->capacity = 0;
}

static void free_tree(struct tree_dataset *t)
{
	if (t->lines) {
		for (int i = 0; i < t->count; i++) {
			free(t->lines[i]);
		}
		free(t->lines);
		t->lines = NULL;
	}
	t->count = 0;
	t->capacity = 0;
}

static bool load_tasks(struct task_dataset *d)
{
	FILE *fp = fopen(PROC_LINEAR, "r");
	if (!fp)
		return false;

	d->count = 0;
	d->total = 0;
	d->user_count = 0;
	d->kernel_count = 0;
	d->running = 0;
	d->sleeping = 0;
	d->disk_sleep = 0;
	d->stopped = 0;
	d->zombie = 0;

	char *line = NULL;
	size_t len = 0;
	ssize_t nread;

	while ((nread = getline(&line, &len, fp)) != -1) {
		if (line[0] == '=' || strstr(line, "PID      TGID"))
			continue;

		if (strstr(line, "Summary:")) {
			sscanf(line, "Summary: Total Tasks: %d | User: %d | Kernel: %d | Running: %d | Sleeping: %d | DiskSleep: %d | Stopped: %d | Zombie: %d",
			       &d->total, &d->user_count, &d->kernel_count, &d->running, &d->sleeping, &d->disk_sleep, &d->stopped, &d->zombie);
			continue;
		}

		struct task_entry item;
		int parsed = sscanf(line, "%d %d %d %u %c %d %d %15s %63s",
				    &item.pid, &item.tgid, &item.ppid, &item.uid,
				    &item.state, &item.prio, &item.nice, item.type, item.comm);

		if (parsed >= 9) {
			if (d->count >= d->capacity) {
				int new_cap = d->capacity == 0 ? 256 : d->capacity * 2;
				struct task_entry *new_items = realloc(d->items, new_cap * sizeof(struct task_entry));
				if (!new_items)
					break;
				d->items = new_items;
				d->capacity = new_cap;
			}
			d->items[d->count++] = item;
		}
	}

	free(line);
	fclose(fp);
	return true;
}

static bool load_tree(struct tree_dataset *t)
{
	FILE *fp = fopen(PROC_TREE, "r");
	if (!fp)
		return false;

	free_tree(t);

	char *line = NULL;
	size_t len = 0;
	ssize_t nread;

	while ((nread = getline(&line, &len, fp)) != -1) {
		/* Strip trailing newline */
		if (nread > 0 && line[nread - 1] == '\n')
			line[nread - 1] = '\0';

		if (t->count >= t->capacity) {
			int new_cap = t->capacity == 0 ? 512 : t->capacity * 2;
			char **new_lines = realloc(t->lines, new_cap * sizeof(char *));
			if (!new_lines)
				break;
			t->lines = new_lines;
			t->capacity = new_cap;
		}
		t->lines[t->count++] = strdup(line);
	}

	free(line);
	fclose(fp);
	return true;
}

static int compare_tasks(const void *a, const void *b)
{
	const struct task_entry *t1 = (const struct task_entry *)a;
	const struct task_entry *t2 = (const struct task_entry *)b;
	int res = 0;

	switch (g_sort) {
	case SORT_PID:
		res = t1->pid - t2->pid;
		break;
	case SORT_PPID:
		res = t1->ppid - t2->ppid;
		break;
	case SORT_PRIO:
		res = t1->prio - t2->prio;
		break;
	case SORT_STATE:
		res = t1->state - t2->state;
		break;
	case SORT_COMM:
		res = strcasecmp(t1->comm, t2->comm);
		break;
	}

	return g_sort_asc ? res : -res;
}

static bool task_matches_filter(const struct task_entry *t)
{
	if (g_type_filter == 1 && strcmp(t->type, "user") != 0)
		return false;
	if (g_type_filter == 2 && strcmp(t->type, "kernel") != 0)
		return false;

	if (g_search[0] != '\0') {
		char pid_str[32];
		snprintf(pid_str, sizeof(pid_str), "%d", t->pid);
		if (strstr(pid_str, g_search) == NULL &&
		    strcasestr(t->comm, g_search) == NULL) {
			return false;
		}
	}
	return true;
}

static void init_colors(void)
{
	start_color();
	use_default_colors();

	init_pair(PAIR_HEADER,     COLOR_WHITE,   COLOR_BLUE);
	init_pair(PAIR_STAT_BOX,   COLOR_CYAN,    -1);
	init_pair(PAIR_RUNNING,    COLOR_GREEN,   -1);
	init_pair(PAIR_SLEEPING,   COLOR_CYAN,    -1);
	init_pair(PAIR_DISK_SLEEP, COLOR_YELLOW,  -1);
	init_pair(PAIR_ZOMBIE,     COLOR_RED,     -1);
	init_pair(PAIR_HIGHLIGHT,  COLOR_BLACK,   COLOR_CYAN);
	init_pair(PAIR_FOOTER,     COLOR_BLACK,   COLOR_WHITE);
	init_pair(PAIR_TREE,       COLOR_GREEN,   -1);
	init_pair(PAIR_TITLE,      COLOR_YELLOW,  -1);
	init_pair(PAIR_DIM,        COLOR_BLUE,    -1);
}

static void render_header(int max_x)
{
	attron(COLOR_PAIR(PAIR_HEADER) | A_BOLD);
	for (int x = 0; x < max_x; x++)
		mvaddch(0, x, ' ');

	mvprintw(0, 2, "TASK LISTER");
	attroff(A_BOLD);
	printw(" | Linux Kernel Monitor (Ring 0)");

	time_t now = time(NULL);
	struct tm *tm_info = localtime(&now);
	char time_str[32];
	strftime(time_str, sizeof(time_str), "%H:%M:%S", tm_info);

	const char *status_str = g_paused ? "[PAUSED]" : "[LIVE]";
	mvprintw(0, max_x - 24, "%s  %s", status_str, time_str);
	attroff(COLOR_PAIR(PAIR_HEADER));
}

static void render_dashboard(int max_x)
{
	/* Draw background box for stats */
	mvprintw(1, 2, "Total: %-4d  |  ", g_tasks.total > 0 ? g_tasks.total : g_tasks.count);

	attron(COLOR_PAIR(PAIR_RUNNING) | A_BOLD);
	printw("Running (R): %-3d  ", g_tasks.running);
	attroff(COLOR_PAIR(PAIR_RUNNING) | A_BOLD);

	attron(COLOR_PAIR(PAIR_SLEEPING));
	printw("Sleeping (S/I): %-4d  ", g_tasks.sleeping);
	attroff(COLOR_PAIR(PAIR_SLEEPING));

	attron(COLOR_PAIR(PAIR_DISK_SLEEP) | A_BOLD);
	printw("DiskSleep (D): %-2d  ", g_tasks.disk_sleep);
	attroff(COLOR_PAIR(PAIR_DISK_SLEEP) | A_BOLD);

	attron(COLOR_PAIR(PAIR_ZOMBIE) | A_BOLD);
	printw("Zombie (Z): %-2d  ", g_tasks.zombie);
	attroff(COLOR_PAIR(PAIR_ZOMBIE) | A_BOLD);

	const char *type_lbl = (g_type_filter == 0) ? "ALL" :
	                       (g_type_filter == 1) ? "USER ONLY" : "KERNEL ONLY";

	const char *sort_lbl = (g_sort == SORT_PID)   ? "PID" :
	                       (g_sort == SORT_PPID)  ? "PPID" :
	                       (g_sort == SORT_PRIO)  ? "PRIO" :
	                       (g_sort == SORT_STATE) ? "STATE" : "COMMAND";

	mvprintw(2, 2, "Filter: ");
	attron(A_BOLD);
	printw("[%s]", type_lbl);
	attroff(A_BOLD);

	printw("   Sort: ");
	attron(A_BOLD);
	printw("[%s %s]", sort_lbl, g_sort_asc ? "ASC" : "DESC");
	attroff(A_BOLD);

	if (g_search[0] != '\0') {
		printw("   Search: ");
		attron(COLOR_PAIR(PAIR_TITLE) | A_BOLD);
		printw("\"%s\"", g_search);
		attroff(COLOR_PAIR(PAIR_TITLE) | A_BOLD);
	}

	/* Divider line */
	attron(COLOR_PAIR(PAIR_DIM));
	for (int x = 0; x < max_x; x++)
		mvaddch(3, x, ACS_HLINE);
	attroff(COLOR_PAIR(PAIR_DIM));
}

static void render_footer(int max_y, int max_x)
{
	attron(COLOR_PAIR(PAIR_FOOTER));
	for (int x = 0; x < max_x; x++)
		mvaddch(max_y - 1, x, ' ');

	if (g_search_mode) {
		mvprintw(max_y - 1, 2, "SEARCH: %s_ (Press ENTER to confirm, ESC to cancel)", g_search);
	} else {
		mvprintw(max_y - 1, 2,
			 "[Tab] %s  [/] Search  [s] Sort  [u] Filter Type  [r] Refresh  [p] %s  [q] Quit",
			 (g_view == VIEW_TABLE) ? "Tree View" : "Table View",
			 g_paused ? "Resume" : "Pause");
	}
	attroff(COLOR_PAIR(PAIR_FOOTER));
}

static void render_not_loaded(int max_y, int max_x)
{
	int box_w = 64;
	int box_h = 10;
	int start_x = (max_x - box_w) / 2;
	int start_y = (max_y - box_h) / 2;

	attron(COLOR_PAIR(PAIR_ZOMBIE) | A_BOLD);
	mvprintw(start_y, start_x, "+--------------------------------------------------------------+");
	mvprintw(start_y + 1, start_x, "|            TASK LISTER KERNEL MODULE NOT LOADED              |");
	mvprintw(start_y + 2, start_x, "+--------------------------------------------------------------+");
	attroff(COLOR_PAIR(PAIR_ZOMBIE) | A_BOLD);

	mvprintw(start_y + 4, start_x + 4, "Interface /proc/task_lister is currently not available.");
	mvprintw(start_y + 5, start_x + 4, "To start the kernel module, run in terminal:");
	attron(COLOR_PAIR(PAIR_RUNNING) | A_BOLD);
	mvprintw(start_y + 6, start_x + 8, "sudo make load    or    ./start.sh");
	attroff(COLOR_PAIR(PAIR_RUNNING) | A_BOLD);

	mvprintw(start_y + 8, start_x + 4, "Press 'r' to retry after loading, or 'q' to exit.");
}

static void render_table_view(int max_y, int max_x)
{
	/* Table Header */
	attron(A_BOLD | COLOR_PAIR(PAIR_TITLE));
	mvprintw(4, 2, "%-8s %-8s %-8s %-6s %-6s %-6s %-6s %-8s %-24s",
		 "PID", "TGID", "PPID", "UID", "STATE", "PRIO", "NICE", "TYPE", "COMMAND");
	attroff(A_BOLD | COLOR_PAIR(PAIR_TITLE));

	int content_top = 5;
	int content_bottom = max_y - 4; /* Leave room for inspector and footer */
	int display_rows = content_bottom - content_top;
	if (display_rows <= 0)
		return;

	/* Filter tasks */
	struct task_entry visible[g_tasks.count + 1];
	int vis_count = 0;
	for (int i = 0; i < g_tasks.count; i++) {
		if (task_matches_filter(&g_tasks.items[i])) {
			visible[vis_count++] = g_tasks.items[i];
		}
	}

	if (vis_count > 0) {
		qsort(visible, vis_count, sizeof(struct task_entry), compare_tasks);
	}

	/* Adjust cursor bounds */
	if (g_selected >= vis_count)
		g_selected = vis_count > 0 ? vis_count - 1 : 0;
	if (g_selected < 0)
		g_selected = 0;

	if (g_selected < g_scroll_offset)
		g_scroll_offset = g_selected;
	if (g_selected >= g_scroll_offset + display_rows)
		g_scroll_offset = g_selected - display_rows + 1;

	/* Render rows */
	for (int i = 0; i < display_rows; i++) {
		int idx = g_scroll_offset + i;
		int row_y = content_top + i;

		/* Clear line */
		move(row_y, 0);
		clrtoeol();

		if (idx >= vis_count)
			continue;

		struct task_entry *t = &visible[idx];
		bool is_sel = (idx == g_selected);

		if (is_sel) {
			attron(COLOR_PAIR(PAIR_HIGHLIGHT) | A_BOLD);
			for (int x = 0; x < max_x; x++)
				mvaddch(row_y, x, ' ');
		}

		/* Determine state color */
		int state_color = (t->state == 'R') ? PAIR_RUNNING :
		                  (t->state == 'D') ? PAIR_DISK_SLEEP :
		                  (t->state == 'Z') ? PAIR_ZOMBIE : PAIR_SLEEPING;

		if (!is_sel)
			attron(COLOR_PAIR(PAIR_STAT_BOX));

		mvprintw(row_y, 2, "%-8d %-8d %-8d %-6u ",
			 t->pid, t->tgid, t->ppid, t->uid);

		if (!is_sel) {
			attroff(COLOR_PAIR(PAIR_STAT_BOX));
			attron(COLOR_PAIR(state_color) | A_BOLD);
		}
		printw("%-6c ", t->state);
		if (!is_sel) {
			attroff(COLOR_PAIR(state_color) | A_BOLD);
			attron(COLOR_PAIR(PAIR_STAT_BOX));
		}

		printw("%-6d %-6d %-8s ", t->prio, t->nice, t->type);

		if (!is_sel)
			attroff(COLOR_PAIR(PAIR_STAT_BOX));

		printw("%-24s", t->comm);

		if (is_sel)
			attroff(COLOR_PAIR(PAIR_HIGHLIGHT) | A_BOLD);
	}

	/* Inspector Pane at bottom */
	attron(COLOR_PAIR(PAIR_DIM));
	for (int x = 0; x < max_x; x++)
		mvaddch(max_y - 3, x, ACS_HLINE);
	attroff(COLOR_PAIR(PAIR_DIM));

	if (vis_count > 0 && g_selected < vis_count) {
		struct task_entry *sel = &visible[g_selected];
		const char *state_desc =
			(sel->state == 'R') ? "Running (Executing/Runqueue)" :
			(sel->state == 'S') ? "Interruptible Sleep (Waiting for event)" :
			(sel->state == 'D') ? "Uninterruptible Disk Sleep (I/O wait)" :
			(sel->state == 'T') ? "Stopped (SIGSTOP signal)" :
			(sel->state == 't') ? "Tracing Stop (Debugger ptrace)" :
			(sel->state == 'Z') ? "Zombie (Terminated, awaiting parent)" :
			(sel->state == 'I') ? "Idle Kernel Task" : "Other";

		mvprintw(max_y - 2, 2, "Selected [PID %d]: %s | PPID: %d | UID: %u | State: %s | Prio: %d (Nice: %d) | %s",
			 sel->pid, sel->comm, sel->ppid, sel->uid, state_desc, sel->prio, sel->nice,
			 strcmp(sel->type, "user") == 0 ? "User Space (mm != NULL)" : "Kernel Thread (mm == NULL)");
	} else {
		mvprintw(max_y - 2, 2, "No matching processes found.");
	}
}

static void render_tree_view(int max_y, int max_x)
{
	int content_top = 4;
	int display_rows = max_y - content_top - 1;
	if (display_rows <= 0)
		return;

	/* Filter tree lines if search active */
	char *vis_lines[g_tree.count + 1];
	int vis_count = 0;

	for (int i = 0; i < g_tree.count; i++) {
		if (g_tree.lines[i][0] == '=')
			continue;
		if (strstr(g_tree.lines[i], "PROCESS HIERARCHY TREE"))
			continue;
		if (strstr(g_tree.lines[i], "Summary:"))
			continue;

		if (g_search[0] != '\0' && strcasestr(g_tree.lines[i], g_search) == NULL)
			continue;

		vis_lines[vis_count++] = g_tree.lines[i];
	}

	if (g_selected >= vis_count)
		g_selected = vis_count > 0 ? vis_count - 1 : 0;
	if (g_selected < 0)
		g_selected = 0;

	if (g_selected < g_scroll_offset)
		g_scroll_offset = g_selected;
	if (g_selected >= g_scroll_offset + display_rows)
		g_scroll_offset = g_selected - display_rows + 1;

	for (int i = 0; i < display_rows; i++) {
		int idx = g_scroll_offset + i;
		int row_y = content_top + i;

		move(row_y, 0);
		clrtoeol();

		if (idx >= vis_count)
			continue;

		bool is_sel = (idx == g_selected);
		if (is_sel) {
			attron(COLOR_PAIR(PAIR_HIGHLIGHT) | A_BOLD);
			for (int x = 0; x < max_x; x++)
				mvaddch(row_y, x, ' ');
			mvprintw(row_y, 2, "%.*s", max_x - 4, vis_lines[idx]);
			attroff(COLOR_PAIR(PAIR_HIGHLIGHT) | A_BOLD);
		} else {
			attron(COLOR_PAIR(PAIR_TREE));
			mvprintw(row_y, 2, "%.*s", max_x - 4, vis_lines[idx]);
			attroff(COLOR_PAIR(PAIR_TREE));
		}
	}
}

int main(void)
{
	initscr();
	cbreak();
	noecho();
	keypad(stdscr, TRUE);
	curs_set(0);
	timeout(1000); /* 1000ms tick for live auto-refresh */
	init_colors();

	bool running = true;
	bool loaded = false;

	while (running) {
		int max_y, max_x;
		getmaxyx(stdscr, max_y, max_x);

		if (!g_paused || g_tasks.count == 0) {
			loaded = load_tasks(&g_tasks);
			if (g_view == VIEW_TREE) {
				load_tree(&g_tree);
			}
		}

		erase();
		render_header(max_x);

		if (!loaded) {
			render_not_loaded(max_y, max_x);
		} else {
			render_dashboard(max_x);
			if (g_view == VIEW_TABLE) {
				render_table_view(max_y, max_x);
			} else {
				render_tree_view(max_y, max_x);
			}
		}

		render_footer(max_y, max_x);
		refresh();

		int ch = getch();
		if (ch == ERR)
			continue;

		if (g_search_mode) {
			if (ch == '\n' || ch == KEY_ENTER) {
				g_search_mode = false;
				curs_set(0);
			} else if (ch == 27) { /* ESC */
				g_search_mode = false;
				g_search[0] = '\0';
				curs_set(0);
			} else if (ch == KEY_BACKSPACE || ch == 127 || ch == '\b') {
				size_t slen = strlen(g_search);
				if (slen > 0)
					g_search[slen - 1] = '\0';
			} else if (isprint(ch)) {
				size_t slen = strlen(g_search);
				if (slen < sizeof(g_search) - 2) {
					g_search[slen] = (char)ch;
					g_search[slen + 1] = '\0';
				}
			}
			g_selected = 0;
			g_scroll_offset = 0;
			continue;
		}

		switch (ch) {
		case 'q':
		case 'Q':
			running = false;
			break;

		case '\t': /* Tab toggles view */
			g_view = (g_view == VIEW_TABLE) ? VIEW_TREE : VIEW_TABLE;
			if (g_view == VIEW_TREE)
				load_tree(&g_tree);
			g_selected = 0;
			g_scroll_offset = 0;
			break;

		case '/': /* Search */
			g_search_mode = true;
			curs_set(1);
			break;

		case 's':
		case 'S':
			if (g_view == VIEW_TABLE) {
				g_sort = (g_sort + 1) % 5;
				g_selected = 0;
				g_scroll_offset = 0;
			}
			break;

		case 'o':
		case 'O':
			g_sort_asc = !g_sort_asc;
			break;

		case 'u':
		case 'U':
			g_type_filter = (g_type_filter + 1) % 3;
			g_selected = 0;
			g_scroll_offset = 0;
			break;

		case 'p':
		case 'P':
			g_paused = !g_paused;
			break;

		case 'r':
		case 'R':
			load_tasks(&g_tasks);
			if (g_view == VIEW_TREE)
				load_tree(&g_tree);
			break;

		case KEY_UP:
		case 'k':
			if (g_selected > 0)
				g_selected--;
			break;

		case KEY_DOWN:
		case 'j':
			g_selected++;
			break;

		case KEY_PPAGE: /* Page Up */
			g_selected -= 15;
			if (g_selected < 0)
				g_selected = 0;
			break;

		case KEY_NPAGE: /* Page Down */
			g_selected += 15;
			break;

		case KEY_HOME:
			g_selected = 0;
			g_scroll_offset = 0;
			break;

		case KEY_END:
			g_selected = 999999;
			break;
		}
	}

	free_tasks(&g_tasks);
	free_tree(&g_tree);
	endwin();
	return 0;
}
