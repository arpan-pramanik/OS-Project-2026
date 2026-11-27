#!/usr/bin/env bash
# start.sh - One-command build, load, and launch for Task Lister TUI

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}"

echo "=========================================================="
echo "          Task Lister Kernel Module & TUI Launcher        "
echo "=========================================================="

# 1. Build if binaries or module are missing
if [ ! -f "task_lister.ko" ] || [ ! -f "tools/tui" ] || [ ! -f "tools/reader" ]; then
    echo ">>> Building kernel module and tools..."
    make
fi

# 2. Check if task_lister is already loaded into kernel
if ! lsmod | grep -q "^task_lister "; then
    echo ">>> Loading task_lister kernel module (requires sudo)..."
    sudo insmod task_lister.ko mode=both
    echo ">>> Module loaded successfully!"
else
    echo ">>> Kernel module task_lister is already loaded."
fi

# 3. Verify procfs nodes
if [ ! -r "/proc/task_lister" ]; then
    echo "ERROR: /proc/task_lister is not accessible."
    exit 1
fi

echo ">>> Launching Task Lister Interactive TUI..."
sleep 0.5

# 4. Launch TUI
./tools/tui

echo ""
echo "=========================================================="
echo "Task Lister TUI exited."
echo "Module is still active in kernel (/proc/task_lister)."
echo "To unload the kernel module, run: make unload (or ./scripts/unload.sh)"
echo "=========================================================="
