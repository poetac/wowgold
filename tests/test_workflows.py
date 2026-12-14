"""The workflow files: they parse, every job has a time limit, the data branch's writers share one queue, actions are
pinned to a commit, and nothing from an event or a secret is pasted into a script (it goes through env: F17)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

WF = Path(__file__).resolve().parents[1] / ".github" / "workflows"
FILES = sorted(WF.glob("*.yml"))
# the workflows that push to the data branch: one concurrency group, queued, never cancelled (a cancelled writer can
# lose a snapshot or an applied decision)
DATA_WRITERS = {"collect", "discord", "research", "research-apply"}
# jobs allowed past an hour: the night watch mostly sleeps between its 10-minute rounds (GitHub stops a job at 6 h)
LONG_JOBS = {("watch", "watch"): 350}


def _load(p: Path) -> dict:
    d = yaml.safe_load(p.read_text(encoding="utf-8"))
    if True in d:            # PyYAML reads the bare key `on` as a boolean
        d["on"] = d.pop(True)
    return d


def test_there_are_workflows():
    assert {p.stem for p in FILES} >= DATA_WRITERS | {"ci"}


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_workflow_shape(path):
    d = _load(path)
    assert d.get("on"), "no trigger"
    assert d.get("jobs"), "no jobs"
    assert "permissions" in d or all("permissions" in j for j in d["jobs"].values()), "token permissions unset"
    conc = d.get("concurrency") or {}
    assert conc or all(j.get("concurrency") for j in d["jobs"].values()), "no concurrency group"
    for name, job in d["jobs"].items():
        limit = LONG_JOBS.get((path.stem, name), 60)
        assert isinstance(job.get("timeout-minutes"), int) and 0 < job["timeout-minutes"] <= limit, f"{name}: timeout-minutes"
        for st in job.get("steps") or []:
            uses = st.get("uses")
            if uses and not uses.startswith("./"):
                assert re.search(r"@[0-9a-f]{40}$", uses.split()[0]), f"{name}: {uses} is not pinned to a commit"
            run = st.get("run") or ""
            # values from an event (issue bodies, titles) or a secret never go into a script's text
            assert not re.search(r"\$\{\{\s*(github\.event\.|secrets\.)", run), f"{name}: '{st.get('name')}' pastes into run"
    if path.stem in DATA_WRITERS:
        assert conc.get("group") == "data-writer" and conc.get("cancel-in-progress") is False and conc.get("queue") == "max"
