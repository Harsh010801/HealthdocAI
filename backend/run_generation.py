#!/usr/bin/env python3
"""
run_generation.py - Runs the training data generator without bash dependencies
"""
import subprocess
import sys

result = subprocess.run(
    [sys.executable, 'generate_training_data.py'],
    cwd=r'd:\webDev\more-projects\college\harsh\backend',
    capture_output=True,
    text=True
)

print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr, file=sys.stderr)

sys.exit(result.returncode)
