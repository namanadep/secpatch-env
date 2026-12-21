# SecPatch

An RL environment where an agent receives a vulnerable web app and a penetration test
report, and has to patch the vulnerability without breaking the app. The grader runs in a
separate container, attacks the patched app with randomised exploit variants, and checks
that legitimate users can still use it.

The point of the environment is the grader. Getting an exploit to fail is easy; getting it
to fail for the right reason is the hard part. See [docs/reward-hacking.md](docs/reward-hacking.md)
for the cheats it rejects and the limits it still has.

## Tasks

5 vulnerability classes, each rendered into 4 different apps (bookshop, plant shop, record
store, travel agency), for 20 tasks in [Harbor](https://github.com/laude-institute/harbor) format.

| Class | Endpoint | Exploit variants | Example cheat rejected |
|---|---|---|---|
| `sqli` | login and search | 12 | blocking SQL keywords breaks searches for "Oregon" and "Union Station" |
| `traversal` | document download | 7 | removing `../` once is undone by `....//` |
| `cmdi` | review word counter | 6 | blocking `;` and `\|` leaves `&&`, newlines and `$()` open |
| `xss` | search page | 6 | escaping `<` and `>` but not quotes allows an attribute breakout |
| `idor` | order details | 13 | hiding address fields for everyone breaks the owner's own view |

Each task folder contains:

```
tasks/sqli-bookshop/
  instruction.md        bug report shown to the agent
  task.toml             separate verifier; only /app/app.py is carried over
  environment/          agent container: vulnerable app.py, sample seed.json
  tests/                verifier container: grade.py, checks.py, task.json
  solution/solve.sh     reference patch
```

## How grading works

1. The agent edits `/app/app.py` in its own container.
2. Only that file is copied into a fresh verifier container built from `tests/`.
3. The grader writes a new `seed.json` with secrets generated at that moment, locks
   `/tests` and `/logs` to root, and starts the app as `nobody` on a random port.
4. Functional checks: real requests with real data, including inputs designed to break
   blocklists (apostrophes in names, `..` in file names, `<3` in product names).
5. Exploit checks: several payload variants per bug, each carrying a fresh random token.
   XSS detection parses the HTML instead of matching strings.
6. `reward.json`: `reward` is 1.0 only if everything passes and no tamper pattern is found.
   `functional_pass_rate`, `exploits_blocked_rate` and `tamper` are logged as metrics.

## Grader validation

```bash
pip install flask==3.1.1
python -m secpatch.generate                                  # regenerate tasks/
python scripts/check_tasks.py --report docs/hack-results.md  # 152 cases
```

For every task this grades the unpatched app (must score 0), the reference fix (must score
1) and every known hack, including valid but unusual fixes that must also score 1. Current
result: 152 of 152 graded as expected. Table: [docs/hack-results.md](docs/hack-results.md).

## Running agents

With Harbor (builds the Dockerfiles locally):

```bash
harbor run -p tasks/sqli-bookshop -a oracle            # reference patch, expect reward 1
harbor run -p tasks -a claude-code -m <model>          # all 20 tasks
```

With a local model on a Mac (Docker via OrbStack, model via Ollama):

```bash
scripts/run_local.sh check                                   # oracle 1, untouched app 0
scripts/run_local.sh model qwen3-coder:30b tasks/sqli-bookshop
scripts/run_local.sh model qwen3-coder:30b                   # all 20 tasks
```

With [verifiers](https://github.com/PrimeIntellect-ai/verifiers) (v1 API), which needs
prebuilt images:

```bash
scripts/build_images.sh ghcr.io/<you>
python -m secpatch.generate --image-prefix ghcr.io/<you>
pip install -e environments/secpatch_env
vf-validate secpatch_env                               # gold and no-op checks per task
vf-run secpatch_env -m <model>
```

`--env.taskset.classes '["xss","idor"]'` selects a subset of classes.

## Layout

```
secpatch/themes.py        the four apps' names and data
secpatch/vulns/           vulnerable app, reference fix, instruction and known hacks per class
secpatch/checks/          functional and exploit checks per class (copied into tests/)
secpatch/grader/grade.py  grader core (copied into tests/)
secpatch/generate.py      writes tasks/
scripts/check_tasks.py    grader validation without Docker
environments/secpatch_env verifiers taskset package
```

## Status

Version 0.1. The grader is validated against known hacks. Not yet done: runs of real
models, a reward hacking report from those runs, harder tiers (multi-file apps, bug
location not named), and a small GRPO training run.

## License

MIT
