import os
from pathlib import Path
import runpy
import sys
import tempfile

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"backend"))
with tempfile.TemporaryDirectory() as folder:
    os.environ["DATABASE_URL"]=str(Path(folder)/"ui-testing.sqlite3")
    os.environ["ROUTING_GRAPH"]=str(root/"data"/"fixtures"/"demo.json")
    runpy.run_module("app.http",run_name="__main__")
