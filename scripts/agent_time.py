#!/usr/bin/env python3
"""Where do Claude Code subagents of this project lose their time? Shows, for each one active lately, the minutes spent
waiting for commands and its longest waits. Usage: scripts/agent_time.py [last minutes, default 30]"""
import datetime, json, re, sys, time
from pathlib import Path

window = float(sys.argv[1]) * 60 if len(sys.argv) > 1 else 1800
root = Path(__file__).resolve().parents[1]
now = time.time()
for log in Path.home().glob(f".claude/projects/{re.sub(r'[^A-Za-z0-9]', '-', str(root))}/*/subagents/agent-*.jsonl"):
    if log.stat().st_mtime < now - window:
        continue
    task, started, waits = "", {}, []
    for line in log.open():
        try:
            entry = json.loads(line)
            at = datetime.datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).timestamp()
            content = entry["message"]["content"]
        except (ValueError, KeyError, TypeError):
            continue
        if isinstance(content, str):
            task = task or content
            continue
        for part in content:
            if part.get("type") == "text" and entry["message"].get("role") == "user":
                task = task or part["text"]
            elif part.get("type") == "tool_use":
                started[part["id"]] = at, part["input"].get("command") or json.dumps(part["input"])
            elif part.get("type") == "tool_result" and part["tool_use_id"] in started:
                begin, what = started.pop(part["tool_use_id"])
                waits.append((max(begin, now - window), at, what))
    waits += [(max(b, now - window), now, "STILL RUNNING " + w) for b, w in started.values() if b > now - 900]
    # commands sent together overlap: count that time once
    busy = end = 0
    for a, b, _ in sorted(w for w in waits if w[1] > now - window):
        busy, end = busy + max(0, b - max(a, end)), max(end, b)
    print(f"\n{log.stem[6:14]}  waited {busy / 60:.0f} of {window / 60:.0f} min  | {' '.join(task.split())[:90]}")
    for a, b, what in sorted((w for w in waits if w[1] > now - window), key=lambda w: w[0] - w[1])[:4]:
        print(f"  {b - a:4.0f} s  {' '.join(what.split())[:150]}")
