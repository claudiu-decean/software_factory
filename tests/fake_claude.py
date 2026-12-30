#!/usr/bin/env python3
"""Fake `claude -p` for tests: emits stream-json calling the Skill named after 'use:' in the prompt."""
import json
import re
import sys

prompt = sys.argv[sys.argv.index("-p") + 1]
m = re.search(r"use:([\w-]+)", prompt)
print(json.dumps({"type": "system", "subtype": "init"}))
if m:
    print(json.dumps({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Skill", "input": {"skill": m.group(1)}}]}}))
print(json.dumps({"type": "result", "subtype": "success", "total_cost_usd": 0.001}))
