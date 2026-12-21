#!/bin/bash
# The agent's /app/app.py has been restored into this fresh container.
mkdir -p /logs/verifier
python3 /tests/grade.py
