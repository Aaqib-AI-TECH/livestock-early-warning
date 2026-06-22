"""Run end to end: generate surveillance data -> detect -> evaluate -> plot."""
import os
import runpy
import sys

HERE = os.path.dirname(__file__)
SRC = os.path.join(HERE, "src")
sys.path.insert(0, SRC)

print(">>> Stage 1: generate surveillance time series with injected outbreaks")
runpy.run_path(os.path.join(SRC, "generate_surveillance_data.py"), run_name="__main__")

print("\n>>> Stage 2: run early-warning detection and evaluate against ground truth")
runpy.run_path(os.path.join(SRC, "detect.py"), run_name="__main__")

print("\n>>> Stage 3: plot alarms")
runpy.run_path(os.path.join(SRC, "plot.py"), run_name="__main__")
