#!/usr/bin/env python3
"""PreToolUse(Read): an image wider or taller than MAX px is read as a downscaled copy.

An image costs about w*h/750 tokens and stays in context for the rest of the session: a 4K desk screenshot read whole
is ~1.6k+ tokens and unreadable detail anyway. Name a file *.full.png (or .full.jpg ...) to read it at full size; crop
to the region you need instead when detail matters. No ffmpeg, or anything unexpected: the Read goes ahead unchanged.
"""
import fnmatch, hashlib, json, os, subprocess, sys

MAX = 1024
EXT = (".png", ".jpg", ".jpeg", ".webp")


def denied(path, cwd):
    """True when a Read deny rule or the sandbox's denyRead covers path: this hook runs before those are checked, so
    its copy must never carry a denied image to an allowed path."""
    real, pats = os.path.realpath(path), []
    for f in (os.path.expanduser("~/.claude/settings.json"), os.path.join(cwd, ".claude/settings.json"),
              os.path.join(cwd, ".claude/settings.local.json")):
        try:
            s = json.load(open(f))
        except (OSError, ValueError):
            continue
        pats += [r[5:-1] for r in (s.get("permissions") or {}).get("deny") or [] if r.startswith("Read(") and r.endswith(")")]
        pats += [d.rstrip("/") + "/**" for d in ((s.get("sandbox") or {}).get("filesystem") or {}).get("denyRead") or []]
        pats += [d for d in ((s.get("sandbox") or {}).get("filesystem") or {}).get("denyRead") or []]
    for p in pats:
        p = os.path.expanduser(p[1:] if p.startswith("//") else p)
        if not os.path.isabs(p):
            p = os.path.join(cwd, p)
        if fnmatch.fnmatch(real, p) or fnmatch.fnmatch(path, p):
            return True
    return False


try:
    ev = json.load(sys.stdin)
    inp = ev.get("tool_input") or {}
    path = inp.get("file_path") or ""
    if not path.lower().endswith(EXT) or ".full." in os.path.basename(path).lower() or not os.path.isfile(path) \
            or denied(path, ev.get("cwd") or os.getcwd()):
        sys.exit(0)
    w, h = map(int, subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x",
         path], capture_output=True, text=True, timeout=10).stdout.strip().split("x")[:2])
    if max(w, h) <= MAX:
        sys.exit(0)
    d = os.path.join(os.environ.get("TMPDIR") or "/tmp", "claude-img")
    os.makedirs(d, exist_ok=True)
    st = os.stat(path)
    out = os.path.join(d, hashlib.sha1(f"{path}:{st.st_mtime_ns}:{st.st_size}".encode()).hexdigest()[:16] + ".png")
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf",
                        f"scale={MAX}:{MAX}:force_original_aspect_ratio=decrease", "-frames:v", "1", out],
                       check=True, timeout=30)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "updatedInput": {**inp, "file_path": out},
        "additionalContext": f"image-downscale: {path} ({w}x{h}) read as a {MAX}px copy; for detail, crop it or "
                             "rename it *.full.png"}}))
except Exception:
    pass
sys.exit(0)
