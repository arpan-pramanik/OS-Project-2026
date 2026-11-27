# Makefile for Task Lister Linux Kernel Module & Tools

MODULE_NAME := task_lister
obj-m := $(MODULE_NAME).o

KDIR ?= /lib/modules/$(shell uname -r)/build
PWD  := $(shell pwd)
CC   ?= gcc
CFLAGS ?= -O2 -Wall -Wextra
NCURSES_LIBS ?= -lncursesw

# Default target: build kernel module and userspace tools
all: module tools

# Build kernel module
module:
	$(MAKE) -C $(KDIR) M=$(PWD) modules

# Build userspace companion reader and interactive TUI
tools: tools/reader tools/tui

tools/reader: tools/reader.c
	$(CC) $(CFLAGS) -o $@ $<

tools/tui: tools/tui.c
	$(CC) $(CFLAGS) -o $@ $< $(NCURSES_LIBS)

# Clean all artifacts
clean:
	$(MAKE) -C $(KDIR) M=$(PWD) clean
	rm -f *.o *.ko *.mod *.mod.c *.order *.symvers .*.cmd
	rm -rf .tmp_versions
	rm -f tools/reader tools/tui

# Check kernel module metadata
info:
	@modinfo $(MODULE_NAME).ko

# One-command build, load and launch TUI
start: run

run:
	@./start.sh

# Launch TUI directly (assumes module already loaded)
tui: tools/tui
	@./tools/tui

# Load kernel module (requires sudo)
load:
	@./scripts/load.sh

# Unload kernel module (requires sudo)
unload:
	@./scripts/unload.sh

# Run validation checks
test:
	@./scripts/verify.sh

# View module output from dmesg
dmesg:
	dmesg | grep "\[task_lister\]" | tail -n 50

# Quick view procfs files
cat-linear:
	@cat /proc/task_lister

cat-tree:
	@cat /proc/task_lister_tree

# Generate presentation deck
ppt:
	@python3 scripts/generate_ppt.py
	@libreoffice --headless --convert-to pdf presentation/task_lister_presentation.pptx --outdir presentation/

.PHONY: all module tools clean info start run tui load unload test dmesg cat-linear cat-tree ppt
