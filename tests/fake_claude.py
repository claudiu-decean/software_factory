"""Fake `claude -p --output-format stream-json` for trigger_evals tests.

Reads the prompt from stdin. FAKE_CLAUDE_MAP is a JSON file of {substring: skill}; the first
substring found in the prompt decides which skill the fake "loads". A prompt with no match ends
without a skill. FAKE_CLAUDE_ARGS, if set, is a file the argv is appended to (one JSON line).
"""
import json
import os
import sys

prompt = sys.stdin.read()
if os.environ.get("FAKE_CLAUDE_ARGS"):
    with open(os.environ["FAKE_CLAUDE_ARGS"], "a") as f:
        skills_dir = os.path.join(".claude", "skills")
        visible = sorted(d for d in os.listdir(skills_dir)
                         if os.path.isfile(os.path.join(skills_dir, d, "SKILL.md"))) if os.path.isdir(skills_dir) else []
        f.write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(), "skills": visible}) + "\n")
mapping = json.load(open(os.environ["FAKE_CLAUDE_MAP"])) if os.environ.get("FAKE_CLAUDE_MAP") else {}
skill = next((s for sub, s in mapping.items() if sub in prompt), None)


def emit(obj):
    print(json.dumps(obj), flush=True)


emit({"type": "system", "subtype": "init", "skills": sorted(set(mapping.values()))})
if skill == "__read_first__":
    emit({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Read", "input": {"file_path": "README.md"}}]}})
    skill = "plugin:build-debugging"
if skill:
    emit({"type": "assistant", "message": {"content": [
        {"type": "text", "text": "Loading the skill."},
        {"type": "tool_use", "name": "Skill", "input": {"skill": skill}}]}})
emit({"type": "result", "subtype": "success", "result": "done"})
