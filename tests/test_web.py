"""The web version (web/): the page loads exactly the Python files listed in
web/app.js, so check that list is complete by running the game from a folder
that holds only those files."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = (ROOT / "web" / "app.js").read_text()


def listed_files():
    block = re.search(r"const PY_FILES = \[(.*?)\];", APP, re.S).group(1)
    return re.findall(r'"([^"]+)"', block)


def test_listed_files_exist():
    for name in listed_files():
        assert (ROOT / "skaterrpg" / name).is_file(), name


def test_every_data_file_is_listed():
    data = {f"data/{p.name}" for p in (ROOT / "skaterrpg" / "data").iterdir() if p.is_file()}
    assert data <= set(listed_files())


def test_the_game_runs_from_only_the_listed_files(tmp_path):
    for name in listed_files():
        target = tmp_path / "skaterrpg" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "skaterrpg" / name, target)
    script = """
import json
from skaterrpg.webapi import WebGame
game = WebGame(2)
game.roll_recruit(14)
events = game.take_recruit("quick")["events"]
view = game.start_competition(events[0]["id"])
for _ in range(400):
    if view["type"] == "competition_done":
        break
    if view["type"] == "segment_done":
        view = game.next_segment()
    elif view["type"] == "attempt":
        view = game.answer({"errors": 0, "elapsed": 1.0, "timed_out": False})
    else:
        view = game.answer({})
print(json.dumps(view["type"]))
"""
    script = f"import sys; sys.path.insert(0, {str(tmp_path)!r})\n" + script  # only the copied files, nothing else
    result = subprocess.run([sys.executable, "-I", "-c", script], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == "competition_done"


def test_pages_entry_points_exist():
    assert (ROOT / "index.html").is_file() and (ROOT / ".nojekyll").is_file()
    page = (ROOT / "web" / "index.html").read_text()
    assert "pyodide" in page and "app.js" in page
