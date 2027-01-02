"""Ready-made. Combines your step 05 (jobs) and step 08 (one-shot/HITL) into one API for the step 09 UI.

Run from the 08_hr_project_stepwise_learning folder:
    uv run uvicorn api_glue:app --port 8000
Set USE_SOLUTIONS=1 to use the reference solutions instead of your own files.
"""
import importlib.util
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
USE_SOLUTIONS = os.getenv("USE_SOLUTIONS") == "1"


def _load(folder: str, name: str):
    path = ROOT / ("solutions" if USE_SOLUTIONS else folder) / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


jobs = _load("05_job_api", "05_job_api")
hitl = _load("08_oneshot_and_hitl", "08_oneshot_and_hitl")

app = jobs.app
app.include_router(hitl.router)
