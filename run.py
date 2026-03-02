import os, sys
import asyncio

# Ensure src is importable when running python run.py
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from coordinator.launch_manager import run_sample

if __name__ == "__main__":
    run_sample()
