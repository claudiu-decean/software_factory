#!/usr/bin/env python3
"""Fake `claude -p` for tests: emits stream-json calling the Skill named after 'use:' in the prompt, if installed."""
import json
import re
import sys
from pathlib import Path

prompt = sys.argv[sys.argv.index("-p") + 1]
m = re.search(r"use:([\w-]+)", prompt)
print(json.dumps({"type": "system", "subtype": "init"}))
if m and (Path(".claude/skills") / m.group(1)).is_dir():   # only skills installed in the project
    print(json.dumps({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Skill", "input": {"skill": m.group(1)}}]}}))
print(json.dumps({"type": "result", "subtype": "success", "total_cost_usd": 0.001}))
