"""Fake `claude -p --output-format stream-json` for trigger_evals tests.

Reads the prompt from stdin. FAKE_CLAUDE_MAP is a JSON file of {substring: skill}; the first
substring found in the prompt decides which skill the fake "loads". A prompt with no match ends
without a skill.

A "skill" can instead name a failure: __hang__ (never answers), __flood__ (1 MB of stderr, then
loads build-debugging), __api_error__ (an error result), __exit__ (dies with a message on stderr).
__grandchild__ (hangs with a child of its own holding stdout), __silent__ (exits 0 with no result),
__junk__ (a JSON line that is not an object, then loads build-debugging).
A skill whose installed SKILL.md contains BROKEN is never loaded, so two skills dirs can differ.
A list of values is used one per call for that prompt, cycling (needs FAKE_CLAUDE_ARGS and --jobs 1).
FAKE_CLAUDE_ARGS, if set, is a file the argv is appended to (one JSON line).
"""
import json
import os
import subprocess
import sys
import time

prompt = sys.stdin.read()
if os.environ.get("FAKE_CLAUDE_ARGS"):
    with open(os.environ["FAKE_CLAUDE_ARGS"], "a") as f:
        skills_dir = os.path.join(".claude", "skills")
        visible = sorted(d for d in os.listdir(skills_dir)
                         if os.path.isfile(os.path.join(skills_dir, d, "SKILL.md"))) if os.path.isdir(skills_dir) else []
        f.write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(), "skills": visible, "prompt": prompt, "pid": os.getpid()}) + "\n")
mapping = json.load(open(os.environ["FAKE_CLAUDE_MAP"])) if os.environ.get("FAKE_CLAUDE_MAP") else {}
skill = next((s for sub, s in mapping.items() if sub in prompt), None)
if isinstance(skill, list):
    with open(os.environ["FAKE_CLAUDE_ARGS"]) as f:
        seen = sum(json.loads(line)["prompt"] == prompt for line in f)
    skill = skill[(seen - 1) % len(skill)]


def emit(obj):
    print(json.dumps(obj), flush=True)


if skill == "__exit__":
    sys.stderr.write("fatal: cannot reach the API\n")
    sys.exit(1)
if skill == "__silent__":
    sys.exit(0)
if skill == "__junk__":
    print("123", flush=True)
    skill = "build-debugging"
if skill == "__grandchild__":
    subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    skill = "__hang__"
if skill == "__flood__":
    sys.stderr.write("noise\n" * 200000)  # far past a pipe buffer, before any stdout
    sys.stderr.flush()
    skill = "build-debugging"
emit({"type": "system", "subtype": "init", "skills": sorted({v for v in mapping.values() if isinstance(v, str)})})
if skill == "__hang__":
    sys.stderr.write("still waiting on the API\n")
    sys.stderr.flush()
    time.sleep(60)
    sys.exit(0)
if skill == "__api_error__":
    emit({"type": "result", "subtype": "success", "is_error": True, "result": "API Error: 529 overloaded"})
    sys.exit(1)
if skill == "__read_first__":
    emit({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Read", "input": {"file_path": "README.md"}}]}})
    skill = "plugin:build-debugging"
if skill:
    installed = os.path.join(".claude", "skills", skill.rsplit(":", 1)[-1], "SKILL.md")
    if os.path.isfile(installed):
        with open(installed) as f:
            if "BROKEN" in f.read():
                skill = None
if skill:
    emit({"type": "assistant", "message": {"content": [
        {"type": "text", "text": "Loading the skill."},
        {"type": "tool_use", "name": "Skill", "input": {"skill": skill}}]}})
emit({"type": "result", "subtype": "success", "result": "done"})
