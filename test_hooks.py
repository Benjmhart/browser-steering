#!/usr/bin/env python3
"""python3 test_hooks.py: both hooks, as Claude Code runs them (JSON on stdin, JSON or nothing on stdout)."""
import json, os, shutil, subprocess, sys, tempfile
HERE = tempfile.mkdtemp()
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hooks")


def run(hook, ev):
    r = subprocess.run([sys.executable, os.path.join(H, hook)], input=json.dumps(ev), capture_output=True, text=True,
                       timeout=60, cwd=HERE)   # a folder without settings of its own
    assert r.returncode == 0, r
    return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else None


# browser-budget: smaller defaults, never overriding what the call sets itself
B = "browser-budget.py"
o = run(B, {"tool_name": "mcp__claude-in-chrome__read_page", "tool_input": {"tabId": 1}})
assert o["updatedInput"] == {"tabId": 1, "max_chars": 6000, "filter": "interactive"}, o
assert run(B, {"tool_name": "mcp__claude-in-chrome__read_page", "tool_input": {"ref_id": "r", "max_chars": 9}}) is None
o = run(B, {"tool_name": "mcp__claude-in-chrome__get_page_text", "tool_input": {}})
assert o["updatedInput"] == {"max_chars": 6000}, o
o = run(B, {"tool_name": "mcp__claude-in-chrome__browser_batch", "tool_input": {"actions": [
    {"name": "navigate", "input": {"url": "u"}}, {"name": "get_page_text", "input": {}}]}})
assert o["updatedInput"]["actions"][1]["input"] == {"max_chars": 6000} and o["updatedInput"]["actions"][0]["input"] == {"url": "u"}
assert run(B, {"tool_name": "Bash", "tool_input": {"command": "ls"}}) is None
assert run(B, {}) is None   # anything unexpected: the call goes ahead

# image-downscale: a big image is read as a 1024 px copy; small, *.full.* and non-images untouched
I = "image-downscale.py"
if shutil.which("ffmpeg"):
    d = tempfile.mkdtemp()
    big, small, full = (os.path.join(d, n) for n in ("big.png", "small.png", "big.full.png"))
    for f, size in ((big, "1920x1080"), (small, "800x600"), (full, "1920x1080")):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=red:s={size}", "-frames:v", "1", f], check=True)
    o = run(I, {"tool_name": "Read", "tool_input": {"file_path": big}})
    out = o["updatedInput"]["file_path"]
    wh = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", out],
                        capture_output=True, text=True).stdout.strip()
    assert wh == "1024x576", wh
    assert run(I, {"tool_name": "Read", "tool_input": {"file_path": small}}) is None
    assert run(I, {"tool_name": "Read", "tool_input": {"file_path": full}}) is None
    # a path a deny rule covers is never copied: the copy would carry a denied image to an allowed path
    c = tempfile.mkdtemp(); os.makedirs(os.path.join(c, ".claude"))
    json.dump({"permissions": {"deny": [f"Read({d}/**)"]}}, open(os.path.join(c, ".claude", "settings.local.json"), "w"))
    assert run(I, {"tool_name": "Read", "cwd": c, "tool_input": {"file_path": big}}) is None
    json.dump({"sandbox": {"filesystem": {"denyRead": [d]}}}, open(os.path.join(c, ".claude", "settings.local.json"), "w"))
    assert run(I, {"tool_name": "Read", "cwd": c, "tool_input": {"file_path": big}}) is None
    # the session has moved into a subfolder: the project's rules still count, relative ones too; broken settings deny
    big2 = os.path.join(c, "big.png"); shutil.copy(big, big2); os.makedirs(os.path.join(c, "sub"))
    ev = {"tool_name": "Read", "cwd": os.path.join(c, "sub"), "tool_input": {"file_path": big2}}
    os.environ["CLAUDE_PROJECT_DIR"] = c
    json.dump({"permissions": {"deny": ["Read(./*.png)"]}}, open(os.path.join(c, ".claude", "settings.local.json"), "w"))
    assert run(I, ev) is None
    open(os.path.join(c, ".claude", "settings.local.json"), "w").write("{broken")
    assert run(I, ev) is None
    open(os.path.join(c, ".claude", "settings.local.json"), "w").close()   # empty: no rules
    assert run(I, ev)
    del os.environ["CLAUDE_PROJECT_DIR"]
else:
    print("skipped image-downscale: no ffmpeg")
assert run(I, {"tool_name": "Read", "tool_input": {"file_path": "/etc/hostname"}}) is None
print("ok")
