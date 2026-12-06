#!/usr/bin/env python3
"""PreToolUse(claude-in-chrome read_page / get_page_text / browser_batch): smaller defaults.

Both tools default to 50,000 characters (~12k tokens) and read_page to every element, hidden ones included. Unless
the call sets them itself: max_chars 6000, and read_page without ref_id reads interactive elements only. Pass
max_chars / filter "all" / ref_id explicitly when you really need more. Errors: the call goes ahead unchanged.
"""
import json, sys

CHARS = 6000


def trim(name, inp):
    name = name.rsplit("__", 1)[-1]
    if name in ("read_page", "get_page_text") and "max_chars" not in inp:
        inp = {**inp, "max_chars": CHARS}
    if name == "read_page" and "filter" not in inp and "ref_id" not in inp:
        inp = {**inp, "filter": "interactive"}
    return inp


try:
    ev = json.load(sys.stdin)
    tool, inp = ev["tool_name"], ev.get("tool_input") or {}
    if tool.endswith("__browser_batch"):
        new = {**inp, "actions": [{**a, "input": trim(a.get("name", ""), a.get("input") or {})}
                                  for a in inp.get("actions", [])]}
    else:
        new = trim(tool, inp)
    if new != inp:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": new}}))
except Exception:
    pass
sys.exit(0)
