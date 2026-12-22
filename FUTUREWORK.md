# Future work

Current state: 20 tasks, grader validated on 152 of 152 cases, first real-model runs done
(see [README](README.md#status)). Nothing below blocks using the environment. Items are in
priority order within each section.

## Evaluation runs

Times are for a 32 GB Apple Silicon Mac running Qwen3 Coder 30B in Ollama, estimated from
the first run.

- [ ] **Docker check of the updated `sqli` tasks** (about 10 minutes). The search checks
  changed after the first run and have been tested only without Docker. On all four `sqli`
  tasks, the reference patch should score 1 and the untouched app 0.
- [ ] **Three more terminus-2 trials per task** (about 6 hours). The first run had one trial
  per task, so 15/20 could be partly luck.
- [ ] **Claude Code on the 15 tasks it has not run** (about 4 hours). It has run only the five
  bookshop tasks, so the two agents can't be compared fairly yet.
- [ ] **A second model on all 20 tasks** (about 2 hours or more), to see whether the tasks
  separate stronger models from weaker ones.

Commands for the first three:

```bash
for t in bookshop plants music travel; do
  harbor run -p tasks/sqli-$t -a oracle -o jobs --job-name r2-check-oracle-sqli-$t
  harbor run -p tasks/sqli-$t -a nop    -o jobs --job-name r2-check-nop-sqli-$t
done

harbor run -p tasks -a terminus-2 -m ollama_chat/secpatch-qwen3-coder \
  --ak api_base=http://localhost:11434 -n 1 --n-samples 3 -o jobs --job-name r2-t2-qwen3

PREFIX=r2-cc-qwen3 scripts/run_cc.sh {sqli,traversal,cmdi,xss,idor}-{plants,music,travel}
```

Summarise each run separately, for example
`python scripts/summarize_jobs.py --jobs 'r2-t2-*' --tag r2-t2`, and read the patches that
scored 1 as well as the failures. That is how the `sqli` grader gap was found.

## Grader

- [ ] Sample exploit variants from a larger grammar at grading time, and keep a held-out set.
  The variants are currently a fixed list per class with random tokens.
- [ ] Decide whether stored XSS is in scope. If so, add item names that contain markup.

## Harder tasks

- [ ] Apps with several files.
- [ ] Reports that do not name the location of the bug.

## Training

- [ ] A small GRPO training run, checking whether the model learns to fix bugs or to game
  the reward.
