#!/usr/bin/env bash
set -euo pipefail

# NOTE: FastMCP can run different transports depending on environment.
# This script is provided as a placeholder if you choose to run servers as separate processes.
# For the included coordinator, in-memory Client(server) is used by default.

echo "For now, run coordinator in-memory:"
echo "  python -m coordinator.launch_manager"
