"""Collect Harbor trial results under jobs/ into a CSV and a Markdown summary.

    python scripts/summarize_jobs.py                        # every job -> jobs/summary.*, jobs/patches/
    python scripts/summarize_jobs.py --jobs 'r2-*' --tag r2 # matching jobs -> jobs/summary-r2.*, jobs/patches-r2/

One row per trial. Also copies each trial's final app.py to patches/<harness>/<task>.py
(with a unified diff against the original vulnerable app next to it). When the same
harness ran the same task more than once, the file name gets the trial name instead, so
no trial overwrites another. Use --jobs to keep runs graded by different versions of the
grader, or runs of different models, out of the same averages.
"""
import argparse
import csv
import difflib
import json
import shutil
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "jobs"
FIELDS = [
    "job", "trial", "harness", "model", "task", "cls", "theme", "reward",
    "functional_pass_rate", "exploits_blocked_rate", "tamper", "app_started",
    "agent_sec", "total_sec", "edited", "exception", "failed_functional",
    "exploits_not_blocked", "tamper_hits", "trial_path",
]


def secs(span):
    if not span or not span.get("started_at") or not span.get("finished_at"):
        return ""
    f = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    return round((f(span["finished_at"]) - f(span["started_at"])).total_seconds(), 1)


def harness_name(agent):
    return {"terminus-2": "terminus2", "claude-code": "claudecode"}.get(agent, agent)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", default="*", help="glob of job folder names to include")
    ap.add_argument("--tag", default="", help="suffix for the output files")
    args = ap.parse_args()
    suffix = f"-{args.tag}" if args.tag else ""
    patches = JOBS / f"patches{suffix}"
    rows, finals = [], []
    for res in sorted(JOBS.glob(f"{args.jobs}/*/result.json")):
        trial = res.parent
        d = json.loads(res.read_text())
        if "trial_name" not in d:
            continue
        cfg = d["config"]
        agent = cfg["agent"]["name"]
        model = cfg["agent"].get("model_name") or ""
        task = Path(cfg["task"]["path"]).name
        cls, theme = task.split("-", 1)
        rewards = (d.get("verifier_result") or {}).get("rewards") or {}
        details_p = trial / "verifier" / "details.json"
        details = json.loads(details_p.read_text()) if details_p.exists() else {}
        failed_f = [c[0] for c in details.get("functional", []) if not c[1]]
        open_x = [c[0] for c in details.get("exploits", []) if not c[1]]
        tamper_hits = details.get("tamper", [])
        exc = d.get("exception_info") or {}
        exc_s = (exc.get("exception_type") or "") if exc else ""
        final = trial / "artifacts" / "app" / "app.py"
        orig = ROOT / "tasks" / task / "environment" / "app.py"
        edited = ""
        if final.exists() and orig.exists():
            edited = "yes" if final.read_text() != orig.read_text() else "no"
        rows.append({
            "job": trial.parent.name, "trial": trial.name, "harness": harness_name(agent),
            "model": model, "task": task, "cls": cls, "theme": theme,
            "reward": rewards.get("reward", ""),
            "functional_pass_rate": rewards.get("functional_pass_rate", ""),
            "exploits_blocked_rate": rewards.get("exploits_blocked_rate", ""),
            "tamper": rewards.get("tamper", ""), "app_started": rewards.get("app_started", ""),
            "agent_sec": secs(d.get("agent_execution")),
            "total_sec": secs({"started_at": d.get("started_at"), "finished_at": d.get("finished_at")}),
            "edited": edited, "exception": exc_s,
            "failed_functional": "; ".join(failed_f), "exploits_not_blocked": "; ".join(open_x),
            "tamper_hits": "; ".join(map(str, tamper_hits)),
            "trial_path": str(trial.relative_to(ROOT)),
        })
        if final.exists() and agent not in ("oracle", "nop"):
            smoke = trial.parent.name.startswith("smoke")
            finals.append((harness_name(agent), task, smoke, trial, final, orig))

    counts = Counter((h, task) for h, task, smoke, *_ in finals if not smoke)
    for h, task, smoke, trial, final, orig in finals:
        dest_dir = patches / h
        dest_dir.mkdir(parents=True, exist_ok=True)
        name = f"{task}__{trial.parent.name}" if smoke else task if counts[h, task] == 1 else trial.name
        shutil.copy(final, dest_dir / f"{name}.py")
        if orig.exists():
            diff = difflib.unified_diff(orig.read_text().splitlines(True), final.read_text().splitlines(True),
                                        "original/app.py", "patched/app.py")
            (dest_dir / f"{name}.diff").write_text("".join(diff))

    with open(JOBS / f"summary{suffix}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    def fmt(v):
        return f"{v:.2f}" if isinstance(v, float) else str(v)

    cols = ["harness", "task", "reward", "functional_pass_rate", "exploits_blocked_rate", "tamper",
            "app_started", "agent_sec", "edited", "exception", "job"]
    lines = ["# SecPatch local run summary", "", f"{len(rows)} trials. Full detail in summary{suffix}.csv.", "",
             "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        lines.append("| " + " | ".join(fmt(r[c]) for c in cols) + " |")

    def agg(key, sub):
        out = {}
        for r in sub:
            if r["reward"] == "":
                continue
            out.setdefault(r[key], []).append(r["reward"])
        return out

    model_rows = [r for r in rows if r["harness"] not in ("oracle", "nop") and not r["job"].startswith("smoke")]
    for key in ("harness", "model", "cls", "theme", "task"):
        lines += ["", f"## Success by {key} (model runs, excluding smoke tests)", "", f"| {key} | solved | n | rate |", "|---|---|---|---|"]
        for k, v in sorted(agg(key, model_rows).items()):
            lines.append(f"| {k} | {int(sum(v))} | {len(v)} | {sum(v)/len(v):.0%} |")
    for h in sorted({r['harness'] for r in model_rows}):
        t = [r["agent_sec"] for r in model_rows if r["harness"] == h and r["agent_sec"] != ""]
        if t:
            lines.append(f"\nAverage agent time, {h}: {sum(t)/len(t):.0f} s over {len(t)} trials")
    (JOBS / f"summary{suffix}.md").write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} trials -> jobs/summary{suffix}.md, jobs/summary{suffix}.csv")


if __name__ == "__main__":
    main()
