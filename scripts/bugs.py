#!/usr/bin/env python3
"""Reports of bugs made in the game with F2 (docs/BUGS.md).

scripts/bugs.py                        all open reports, one line each
scripts/bugs.py --all                  also those that are closed
scripts/bugs.py 7                      one report: words, battle, what is in the folder, what the trace tells
scripts/bugs.py 7 --men 40             who stood within 40 m of the player in the last second
scripts/bugs.py 7 --close "what was done"   status fixed; --close with --as known|not-a-bug|duplicate for another one
scripts/bugs.py 7 --note "..."         a note, the report stays open
"""
import argparse, base64, collections, datetime, gzip, json, math, os, pathlib, struct, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
PLACES = [pathlib.Path(os.environ["NK_BUGS"])] if "NK_BUGS" in os.environ else [ROOT / "analytics.local/bugs", pathlib.Path.home() / ".local/share/godot/app_userdata/Neon Knights/bugs"]


def reports():
    for place in PLACES:
        for f in sorted(place.glob("BUG-*/report.json")):
            try:
                yield f.parent, json.loads(f.read_text())
            except ValueError:
                print(f"{f} cannot be read", file=sys.stderr)


def trace(folder):
    f = folder / "trace.jsonl.gz"
    return [json.loads(l) for l in gzip.decompress(f.read_bytes()).decode().splitlines()] if f.exists() else []


def men(row):
    for kind, hp, x, z, job, busy in struct.iter_unpack("<BBHHBB", base64.b64decode(row["men"])):
        yield kind & 127, kind >> 7, hp, x / 20, z / 20, job, busy & 1, busy >> 1 & 1


def line(d):
    b = d.get("battle") or {}
    o = b.get("options", {})
    where = f"{o['map']} {o['mode'] if 'mode' in o else 'M01'} {b['second']:.0f} s" if o else d["page"]
    return f"{d['id']}  {d['status']:9} {d['made'].replace('T', ' ')}  {where:16} {' '.join(d['text'].split())[:110] or '(no words)'}"


def show(folder, d, near):
    b = d.get("battle") or {}
    print(line(d)); print(f"\nfolder   {folder}\nwords    {d['text'] or '(none, look at the picture)'}\npage     {d['page']}, version {d['game']}, code {d['code'] or '?'}, {d['fps']} FPS")
    for n in d.get("notes", []):
        print(f"note     {n}")
    if b:
        o = b["options"]
        print(f"battle   second {b['second']}, {o.get('map')} {o.get('mode', 'M01')}, {o.get('race')} against {o.get('enemy_race')}, weather {o.get('weather')}, seed {o.get('seed')}\n"
              f"player   {b['unit']}, {'alive' if b['alive'] else 'dead'}, at {b['place']}, yaw {b['yaw']:.2f}, pitch {b['pitch']:.2f}; men {b['men']}, near {b['near']}\nrecord   {b['record'] or 'none'}")
    print("files    " + ", ".join(f"{f.name} ({f.stat().st_size // 1024} KB)" for f in sorted(folder.iterdir())))
    rows = trace(folder); me = [r for r in rows if r["k"] == "me"]
    if me:
        ms = [v for r in me for v in r["frames_ms"]] or [0]
        print(f"\ntrace    {-me[0]['s']:.1f} s, {len(me)} looks; frames {sum(ms) / len(ms):.1f} ms in the middle, {max(ms):.0f} ms the longest")
        for r in me[::max(len(me) // 13, 1)]:
            s = r["state"]; print(f"  {r['s']:6.1f} s  at {s.get('pos')}  eyes {r['eyes']}  yaw {r['yaw']:.2f}  hp {s.get('hp', 0):.0f}  " + " ".join(k for k in ("air", "horse", "reins", "frozen", "tower", "beast", "engine", "perch") if s.get(k)))
        kinds = collections.Counter(int(r["all"][i]) for r in rows if r["k"] == "events" for i in range(0, len(r["all"]), 6))
        names = [w.strip() for w in (ROOT / "game/battle/battle.gd").read_text().split("enum {", 1)[1].split("}", 1)[0].split(",")]
        print("  events " + ", ".join(f"{names[k].lower() if k < len(names) else k} {n}" for k, n in kinds.most_common(14)))
    last = [r for r in rows if r["k"] == "men"]
    if near and last and me and me[-1]["state"].get("pos"):
        x, _, z = me[-1]["state"]["pos"]
        for kind, team, hp, mx, mz, job, busy, own in sorted(men(last[-1]), key=lambda m: math.dist((x, z), m[3:5])):
            if (far := math.dist((x, z), (mx, mz))) <= near:
                print(f"  {'you' if own else 'ours' if team == 0 else 'enemy':5} U{kind + 1:02}  {far:5.1f} m  at {mx:.1f} {mz:.1f}  {hp}% {'fights' if busy else ''}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("report", nargs="?"); a.add_argument("--all", action="store_true"); a.add_argument("--men", type=float); a.add_argument("--close"); a.add_argument("--note")
    a.add_argument("--as", dest="status", default="fixed", choices=["fixed", "known", "not-a-bug", "duplicate"])
    a = a.parse_args(); every = list(reports())
    if not a.report:
        some = [d for _, d in every if a.all or d["status"] == "open"]
        print("\n".join(map(line, some)) or "No open reports."); sys.exit()
    want = f"BUG-{int(a.report.upper().removeprefix('BUG-')):04}"
    folder, d = next(((f, d) for f, d in every if d["id"] == want), (None, None))
    if not d:
        sys.exit(f"{want} is not there")
    if a.close or a.note:
        d.setdefault("notes", []).append(f"{datetime.date.today()} {a.close or a.note}")
        if a.close:
            d["status"] = a.status
        (folder / "report.json").write_text(json.dumps(d, indent="\t", ensure_ascii=False)); print(line(d)); sys.exit()
    show(folder, d, a.men)
