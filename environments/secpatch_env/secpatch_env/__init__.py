"""SecPatch taskset for verifiers (v1 API).

Loads the Harbor-format tasks in this repo's `tasks/` folder (or `--env.taskset.tasks-dir`)
and reuses verifiers' Harbor task runtime, so grading happens in a separate verifier
container that only receives the agent's /app/app.py.

    uv run vf-validate secpatch_env --env.taskset.ignore-dockerfile false
    uv run vf-run secpatch_env -m <model> ...

Container runtimes need prebuilt images: generate the tasks with
`python -m secpatch.generate --image-prefix <registry>` and push them with
`scripts/build_images.sh <registry>`.
"""

from collections.abc import Iterator
from pathlib import Path

from verifiers.v1.taskset import Taskset
from verifiers.v1.tasksets.harbor import HarborConfig, HarborTask
from verifiers.v1.tasksets.harbor.taskset import parse_task

__all__ = ["SecPatchConfig", "SecPatchTaskset"]


def _default_tasks_dir() -> Path:
    here = Path(__file__).resolve().parent
    for candidate in [here / "tasks", *(p / "tasks" for p in here.parents)]:
        if (candidate / "sqli-bookshop" / "task.toml").is_file():
            return candidate
    raise FileNotFoundError("SecPatch tasks/ folder not found; set --env.taskset.tasks-dir")


class SecPatchConfig(HarborConfig):
    dataset: str = "secpatch@0.1.0"
    tasks_dir: Path | None = None
    """Folder of generated Harbor tasks. Defaults to the bundled or repo-root tasks/."""
    classes: list[str] | None = None
    """Optional subset of vulnerability classes: sqli, traversal, cmdi, xss, idor."""


class SecPatchTaskset(Taskset[HarborTask, SecPatchConfig]):
    def load(self) -> Iterator[HarborTask]:
        root = self.config.tasks_dir or _default_tasks_dir()
        dirs = sorted(p.parent for p in Path(root).glob("*/task.toml"))
        if self.config.tasks is not None:
            dirs = [d for d in dirs if d.name in self.config.tasks]
        if self.config.classes is not None:
            dirs = [d for d in dirs if d.name.split("-")[0] in self.config.classes]
        if not dirs:
            raise ValueError(f"no SecPatch tasks found in {root}")
        for idx, task_dir in enumerate(dirs):
            yield HarborTask(parse_task(task_dir, idx, self.config), self.config.task)
