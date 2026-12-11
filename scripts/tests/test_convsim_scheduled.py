"""Dry run of scripts/convsim-scheduled.sh (#1215): a throwaway git repo, fake scripts, fake docker/curl/pgrep.

Never touches the data worktree, the test instance or a database. Checks the post-work split: light steps after
every block, heavy steps (report, labels, chat reader) only once a group (output folder) is over, catch-up of the
heavy work left behind, early discard unchanged, and commits of the expected paths only.

    python3 -m pytest scripts/tests/test_convsim_scheduled.py -q
"""
import json
import os
import subprocess
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[1] / "convsim-scheduled.sh"
BRANCH = "chore/conversation-simulation"

# One fake for every script the runner calls: it logs its call and rewrites its output so each run has a diff.
FAKE_SCRIPT = r'''#!/usr/bin/env python3
import os, sys, time
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, args = os.path.basename(__file__)[:-3], sys.argv[1:]
audit = os.path.join(root, "docs/audit/conversazioni-simulate")
with open(os.path.join(root, "..", "calls.log"), "a") as f:
    f.write(" ".join([name] + args) + "\n")
def touch(rel):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(str(time.time_ns()) + "\n")
if name == "simulate_conversations":
    if "--gate" in args:
        print(os.environ.get("FAKE_GATE", "") if args[args.index("--gate") + 1].endswith(os.environ.get("FAKE_GATE_DIR", "-")) else "")
    elif "--summarize" in args:
        touch("docs/audit/conversazioni-simulate.md")
    else:
        out = args[args.index("--out") + 1]
        touch(os.path.join(out, args[args.index("--personas") + 1] + ".json"))
elif name == "label_decisions":
    touch("docs/audit/conversazioni-simulate/decisioni/classifica.json")
    sys.exit(int(os.environ.get("FAKE_LABELS_RC", "0")))
elif name == "leaderboard_rows":
    touch("docs/audit/conversazioni-simulate/decisioni/classifica-righe.json")
elif name == "experiment_rows":
    touch("docs/audit/esperimenti/modifiche.json")
elif name == "chat_index":
    touch("docs/audit/conversazioni-simulate/decisioni/chat-indice.json")
elif name == "render_conversations":
    touch("docs/audit/conversazioni-simulate/chat/README.md")
'''
FAKE_BIN = {
    # psql through docker: no production activity, no API spend
    "docker": "#!/bin/sh\necho 0\n",
    # Ollama with nothing loaded; test instance /health answers
    "curl": '#!/bin/sh\ncase "$*" in *api/ps*) echo \'{"models":[]}\';; esac\nexit 0\n',
    "pgrep": "#!/bin/sh\nexit 1\n",  # graphify-cron not running
}
SCRIPTS = ("simulate_conversations", "label_decisions", "leaderboard_rows", "experiment_rows", "chat_index",
           "render_conversations")
HEAVY = ("label_decisions", "render_conversations")


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout


def block(bid: str, folder: str, status: str = "pending") -> dict:
    return {"id": bid, "out": f"modelli/{folder}", "model": "m1", "status": status, "attempts": 0,
            "args": ["--only", "QSA", "--personas", bid]}


def setup(tmp: Path, blocks: list[dict]) -> Path:
    root = tmp / "repo"
    (root / "scripts").mkdir(parents=True)
    for name in SCRIPTS:
        p = root / "scripts" / f"{name}.py"
        p.write_text(FAKE_SCRIPT)
        p.chmod(0o755)
    (tmp / "bin").mkdir()
    for name, text in FAKE_BIN.items():
        (tmp / "bin" / name).write_text(text)
        (tmp / "bin" / name).chmod(0o755)
    (tmp / "env").write_text("POSTGRES_USER=u\n")
    (tmp / "testenv").write_text("FORWARD_AUTH_SHARED_SECRET=x\n")
    audit = root / "docs/audit/conversazioni-simulate"
    audit.mkdir(parents=True)
    (audit / "queue.json").write_text(json.dumps({"blocks": blocks}))
    (root / "docs/audit/esperimenti").mkdir(parents=True)
    (root / "docs/audit/esperimenti/modifiche.json").write_text("{}\n")
    (root / "docs/audit/conversazioni-simulate.md").write_text("report\n")
    (root / "graphify-out").mkdir()
    (root / "graphify-out/graph.html").write_text("old\n")
    (root / ".gitignore").write_text(".convsim/\n")
    git(root, "init", "-q", "-b", BRANCH)
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init")
    (root / "graphify-out/graph.html").write_text("other work, not the runner's\n")  # must never be committed
    (root / "notes.txt").write_text("untracked, not the runner's\n")
    return root


def run(tmp: Path, **env: str) -> None:
    full = {**os.environ, "PATH": f"{tmp / 'bin'}:{os.environ['PATH']}", "CONVSIM_ROOT": str(tmp / "repo"),
            "ENV_FILE": str(tmp / "env"), "CONVSIM_TEST_ENV": str(tmp / "testenv"),
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
            **env}
    full.pop("CONVSIM_BLOCK", None)
    full.pop("CONVSIM_CHAIN", None)
    subprocess.run(["bash", str(RUNNER)], env=full, check=True, timeout=120)


def phases(tmp: Path) -> list[tuple[str, set[str]]]:
    """Per simulated block: (block id, scripts called after it, up to the next block); ("-", ...) before any block."""
    out = [("-", set())]
    for line in (tmp / "calls.log").read_text().splitlines():
        name, *args = line.split()
        if name == "simulate_conversations" and "--out" in args:
            out.append((args[args.index("--personas") + 1], set()))
        else:
            out[-1][1].add(name + (" --summarize" if "--summarize" in args else ""))
    return [p for p in out if p[0] != "-" or p[1]]


def committed_files(root: Path) -> set[str]:
    return set(git(root, "log", "--format=", "--name-only", "HEAD", "^HEAD~" + str(int(
        git(root, "rev-list", "--count", "HEAD")) - 1)).split())


def test_heavy_steps_only_at_group_end(tmp_path):
    root = setup(tmp_path, [block("a1", "a"), block("a2", "a"), block("b1", "b"), block("b2", "b")])
    run(tmp_path)
    got = {bid: calls for bid, calls in phases(tmp_path) if bid != "-"}
    for bid in ("a1", "b1"):  # their folder still has blocks to run: light only
        assert not any(h in got[bid] for h in HEAVY), (bid, got[bid])
        assert "simulate_conversations --summarize" not in got[bid]
        assert {"leaderboard_rows", "experiment_rows", "chat_index"} <= got[bid]
    for bid in ("a2", "b2"):  # last block of its folder: heavy too
        assert {"simulate_conversations --summarize", *HEAVY, "leaderboard_rows", "chat_index"} <= got[bid], got[bid]
    log = (root / ".convsim/scheduled.log").read_text()
    assert log.count("post-work light") == 2 and log.count("post-work heavy") == 2
    assert "labels regenerated (" in log  # durations logged
    for bid in ("a1", "a2", "b1", "b2"):
        assert f"committed {bid}\n" in log  # line read by experiment_rows.py for the end estimate
    assert not (root / ".convsim/post-work-pending").read_text()
    # only the runner's paths are committed; other work in the tree stays as it was
    files = committed_files(root)
    assert "docs/audit/esperimenti/modifiche.json" in files and "docs/audit/conversazioni-simulate.md" in files
    assert all(f.startswith("docs/audit/conversazioni-simulate/") or f in (
        "docs/audit/esperimenti/modifiche.json", "docs/audit/conversazioni-simulate.md") for f in files), files
    status = git(root, "status", "--porcelain")
    assert " M graphify-out/graph.html" in status and "?? notes.txt" in status
    assert "docs/" not in status


def test_backlog_caught_up_when_queue_is_empty(tmp_path):
    root = setup(tmp_path, [block("a1", "a", "done")])
    (root / ".convsim").mkdir()
    (root / ".convsim/post-work-pending").write_text("modelli/a\n")  # run cut short after its block
    run(tmp_path)
    assert phases(tmp_path) and phases(tmp_path)[0][0] == "-"
    assert set(HEAVY) <= phases(tmp_path)[0][1]
    assert git(root, "log", "-1", "--format=%s").strip() == "docs: refresh simulated conversation reports"
    assert not (root / ".convsim/post-work-pending").read_text()
    # nothing owed: an empty queue does no post-work at all
    (tmp_path / "calls.log").unlink()
    run(tmp_path)
    assert not (tmp_path / "calls.log").exists()


def test_failed_labels_are_retried(tmp_path):
    root = setup(tmp_path, [block("a1", "a")])
    run(tmp_path, FAKE_LABELS_RC="1")
    assert "modelli/a" in (root / ".convsim/post-work-pending").read_text()
    assert "labels regenerated: failed" in (root / ".convsim/scheduled.log").read_text()
    run(tmp_path)  # next cron tick: queue empty, labels owed -> caught up
    assert not (root / ".convsim/post-work-pending").read_text()


def test_early_discard_unchanged_and_closes_the_group(tmp_path):
    blocks = [block(f"c{i}", "c") for i in range(1, 7)] + [block("d1", "d")]
    root = setup(tmp_path, blocks)
    run(tmp_path, FAKE_GATE="testo corrotto 9% > 5%", FAKE_GATE_DIR="modelli/c")
    q = {b["id"]: b for b in json.loads((root / "docs/audit/conversazioni-simulate/queue.json").read_text())["blocks"]}
    assert [q[f"c{i}"]["status"] for i in range(1, 7)] == ["done"] * 4 + ["skipped"] * 2
    assert q["c5"]["note"] == "scarto precoce dopo 4 blocchi: testo corrotto 9% > 5%"
    got = dict(phases(tmp_path))
    assert not any(h in got["c3"] for h in HEAVY)
    assert set(HEAVY) <= got["c4"]  # discarded: nothing left to pick in its folder, heavy at once
    assert set(HEAVY) <= got["d1"]


def test_periodic_catch_up_with_interleaved_folders(tmp_path):
    # Round v5 style: three folders interleaved, so no group ends before the round does.
    blocks = [block(f"{f}{i}", f) for i in range(1, 4) for f in ("e", "g", "q")]
    root = setup(tmp_path, blocks)
    run(tmp_path, CONVSIM_POST_WORK_EVERY="4")
    heavy = [bid for bid, calls in phases(tmp_path) if "label_decisions" in calls]
    # e2: 4th block owed while every folder still has blocks to run (periodic catch-up); e3, g3, q3 end their groups
    assert heavy == ["e2", "e3", "g3", "q3"], heavy
    log = (root / ".convsim/scheduled.log").read_text()
    assert log.count("post-work heavy") == 4 and log.count("post-work light") == 5


def test_labels_timeout_interrupts_with_sigint():
    # SIGINT lets label_decisions.py save its pair cache in its finally block; SIGTERM would lose it.
    assert "timeout -s INT -k 2m 30m python3 \"$ROOT/scripts/label_decisions.py\"" in RUNNER.read_text()


def test_early_discard_counts_archived_blocks(tmp_path):
    # Split queue (#1219): three done blocks of the folder in queue-archivio.json, the rest in queue.json.
    root = setup(tmp_path, [block(f"c{i}", "c") for i in range(4, 7)])
    archived = [block(f"c{i}", "c", "done") for i in range(1, 4)]
    (root / "docs/audit/conversazioni-simulate/queue-archivio.json").write_text(json.dumps({"blocks": archived}))
    run(tmp_path, FAKE_GATE="testo corrotto 9% > 5%", FAKE_GATE_DIR="modelli/c")
    q = {b["id"]: b for b in json.loads((root / "docs/audit/conversazioni-simulate/queue.json").read_text())["blocks"]}
    assert [q[f"c{i}"]["status"] for i in range(4, 7)] == ["done", "skipped", "skipped"]
    assert q["c5"]["note"] == "scarto precoce dopo 4 blocchi: testo corrotto 9% > 5%"
