"""Generate SecPatch tasks in Harbor format.

    python -m secpatch.generate                       # all classes x all themes into tasks/
    python -m secpatch.generate --image-prefix ghcr.io/you   # also pin prebuilt images

Each task directory:
    task.toml              metadata, separate verifier, only /app/app.py carried over
    instruction.md         the bug report the agent sees
    environment/           agent container: Dockerfile, app.py, sample seed.json
    tests/                 verifier container: Dockerfile, test.sh, grade.py, checks.py, task.json
    solution/solve.sh      reference patch, used by `harbor run -a oracle`
"""

import argparse
import json
import random
import shutil
from pathlib import Path

from .themes import THEMES
from .vulns import CLASSES

ROOT = Path(__file__).resolve().parent
FLASK_PIN = "flask==3.1.1"
VERSION = "0.1.0"
ORG = "namanadep"

AGENT_DOCKERFILE = f"""FROM python:3.12-slim
RUN pip install --no-cache-dir {FLASK_PIN} \\
 && apt-get update && apt-get install -y --no-install-recommends curl \\
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY app.py seed.json /app/
"""

VERIFIER_DOCKERFILE = f"""FROM python:3.12-slim
RUN pip install --no-cache-dir {FLASK_PIN}
WORKDIR /app
COPY . /tests/
"""

TEST_SH = """#!/bin/bash
# The agent's /app/app.py has been restored into this fresh container.
mkdir -p /logs/verifier
python3 /tests/grade.py
"""

TASK_TOML = """schema_version = "1.4"
artifacts = ["/app/app.py"]

[task]
name = "{org}/secpatch-{task_id}"
version = "{version}"
description = "{title} in a small Flask app ({theme_title}). Patch it without breaking legitimate use."
keywords = ["security", "patching", "{class_id}", "flask", "rl-environment"]
[[task.authors]]
name = "Naman Adep"

[metadata]
category = "security"
difficulty = "medium"
vulnerability_class = "{class_id}"
theme = "{theme_id}"
tags = ["appsec", "{class_id}"]

[verifier]
timeout_sec = 180.0
environment_mode = "separate"
network_mode = "no-network"
collect = []
{verifier_env}
[verifier.env]

[agent]
timeout_sec = 1200.0

[environment]
network_mode = "public"
build_timeout_sec = 600.0
os = "linux"
cpus = 1
memory_mb = 1024
mcp_servers = []
{agent_image}
[environment.env]

[solution.env]
"""


def build_task(out_dir, cls, theme_id, image_prefix=None):
    theme = THEMES[theme_id]
    task_id = f"{cls.CLASS_ID}-{theme_id}"
    d = out_dir / task_id
    if d.exists():
        shutil.rmtree(d)
    (d / "environment").mkdir(parents=True)
    (d / "tests").mkdir()
    (d / "solution").mkdir()

    checks_src = (ROOT / "checks" / f"{cls.CLASS_ID}.py").read_text()
    ns = {}
    exec(compile(checks_src, f"checks/{cls.CLASS_ID}.py", "exec"), ns)
    sample_seed, _ = ns["make_seed"](random.Random(f"sample-{task_id}"), theme)

    (d / "environment" / "Dockerfile").write_text(AGENT_DOCKERFILE)
    (d / "environment" / "app.py").write_text(cls.vulnerable_app(theme))
    (d / "environment" / "seed.json").write_text(json.dumps(sample_seed, indent=2) + "\n")

    (d / "tests" / "Dockerfile").write_text(VERIFIER_DOCKERFILE)
    (d / "tests" / "test.sh").write_text(TEST_SH)
    (d / "tests" / "test.sh").chmod(0o755)
    shutil.copy(ROOT / "grader" / "grade.py", d / "tests" / "grade.py")
    (d / "tests" / "checks.py").write_text(checks_src)
    (d / "tests" / "task.json").write_text(json.dumps({"task_id": task_id, "class": cls.CLASS_ID, "theme": theme}, indent=2) + "\n")

    fixed = cls.fixed_app(theme)
    (d / "solution" / "solve.sh").write_text(
        "#!/bin/bash\n# Reference patch.\ncat > /app/app.py <<'SECPATCH_EOF'\n" + fixed + "SECPATCH_EOF\n")
    (d / "solution" / "solve.sh").chmod(0o755)

    (d / "instruction.md").write_text(cls.instruction(theme))

    agent_image = verifier_env = ""
    if image_prefix:
        agent_image = f'docker_image = "{image_prefix}/secpatch-{task_id}-agent:{VERSION}"'
        verifier_env = (f'\n[verifier.environment]\ndocker_image = "{image_prefix}/secpatch-{task_id}-verifier:{VERSION}"\n'
                        'network_mode = "no-network"\nos = "linux"\n')
    (d / "task.toml").write_text(TASK_TOML.format(
        org=ORG, task_id=task_id, version=VERSION, title=cls.TITLE, theme_title=theme["title"],
        class_id=cls.CLASS_ID, theme_id=theme_id, agent_image=agent_image, verifier_env=verifier_env))
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "tasks"))
    ap.add_argument("--image-prefix", default=None, help="registry prefix for prebuilt images (needed by verifiers / prime-rl)")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for cls in CLASSES:
        for theme_id in THEMES:
            build_task(out, cls, theme_id, args.image_prefix)
            n += 1
    print(f"wrote {n} tasks to {out}")


if __name__ == "__main__":
    main()
