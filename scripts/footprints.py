#!/usr/bin/env python3
"""Reads the records of battles (docs/FOOTPRINTS.md).

scripts/footprints.py                 a line for every battle in analytics.local/battles, and sums over all
scripts/footprints.py FILE            what happened in one battle
scripts/footprints.py FILE --map OUT  a picture: where the player went, fought and died, and where all men stood (needs PIL)
scripts/footprints.py --json          every battle as one line of JSON, for other tools
"""
import argparse, base64, collections, gzip, json, math, pathlib, re, struct, sys, zlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
PLANS = ["none", "mass", "pincer", "feint", "hold", "raid", "bombard", "assault", "regroup", "sally", "keep", "stand", "hunt"]


def read(path):
    """All lines of a record; a part cut off by a crash is left out."""
    data, out = pathlib.Path(path).read_bytes(), []
    while data:
        part = zlib.decompressobj(31)
        try:
            text = part.decompress(data)
        except zlib.error:
            break
        if not part.eof:
            break
        out += [json.loads(l) for l in text.decode().splitlines() if l]
        data = part.unused_data
    return out


def men(line):
    """(kind, team, health %, x, z, task, fights, is the player) of every man in a `units` line."""
    for kind, hp, x, z, job, busy in struct.iter_unpack("<BBHHBB", base64.b64decode(line["men"])):
        yield kind & 127, kind >> 7, hp, x / 20, z / 20, job, busy & 1, busy >> 1 & 1


MEANS = {0: "blow", 1: "shot", 2: "fireball", 3: "hammer wave", 4: "burning", 5: "hooves", 6: "great beast", 7: "engine", 8: "men called", 9: "fall", 10: "falling walls"}
WHY = {1: "not now", 2: "no mana", 3: "still waiting", 4: "nobody there"}
ORDER = re.findall(r"\((\w+), [\d.]+, [\d.]+\)", (ROOT / "native/src/sim/magic.rs").read_text().split("pub const ACTIVE:", 1)[1].split("];", 1)[0])  # of spells in `do` lines
SKILLS = re.findall(r'^\t\["(\w+)", "', (ROOT / "game/profile/skills.gd").read_text(), re.M)


def means(n):
    """Name of what did the harm, a number of native/src/sim/deeds.rs."""
    return SKILLS[n - 64] if 64 <= n < 64 + len(SKILLS) else MEANS.get(n, str(n))


def fallen(line):
    """(killer's kind, his team, victim's kind, his team, x, z, by what, by the player, was the player, by men the player called) of everyone in a `fallen` line; an unknown killer is None, None."""
    for who, whom, x, z, by, flags in struct.iter_unpack("<BBHHBB", base64.b64decode(line["men"])):
        yield *((None, None) if who == 255 else (who & 127, who >> 7)), whom & 127, whom >> 7, x / 20, z / 20, means(by), flags & 1, flags >> 1 & 1, flags >> 2 & 1


def sum_up(path):
    rows = read(path)
    of = collections.defaultdict(list)
    for r in rows:
        of[r["k"]].append(r)
    if not of["head"]:
        return None
    o, me = of["head"][0]["options"], of["me"]
    live = [m for m in me if "at" in m]
    step = 0.25
    walked = sum(d for a, b in zip(live, live[1:]) if b["t"] - a["t"] < 1 and (d := math.dist(a["at"], b["at"])) < 20)
    near = sum(m["near"][1] > 0 for m in live) * step
    last = of["state"][-1] if of["state"] else {}
    told = collections.Counter(e["what"] for e in of["ev"])
    fps = [s["fps"] for s in of["state"][1:-1]] or [0]
    deeds = collections.defaultdict(lambda: [0, 0, 0])
    for _, by, *what in of["sums"][-1]["mine"] if of["sums"] else []:
        deeds[means(by)] = [round(a + b) for a, b in zip(deeds[means(by)], what[:3])]
    end = of["end"][-1] if of["end"] else {"how": "cut off"}
    return {
        "file": pathlib.Path(path).name, "begun": of["head"][0]["begun"], "map": o["map"], "mode": o.get("mode", "M01"), "weather": o["weather"], "race": o["race"], "enemy": o["enemy_race"],
        "commanders": [o.get("commander", "malachar"), o.get("enemy_commander", "malachar")], "difficulty": of["head"][0]["settings"]["difficulty"],
        "how": end["how"], "minutes": round(max((r.get("t", 0) for r in rows[-40:]), default=0) / 60, 1), "score": last.get("score"), "army_kills": last.get("kills"),
        "kills": max([m["kills"] for m in live], default=0), "deaths": max([m["deaths"] for m in live], default=0) + bool(me and me[-1].get("dead")), "blows": max([m["blows"] for m in live], default=0),
        "metres": round(walked), "near_enemies_s": round(near), "alive_s": round(len(live) * step), "dead_s": round((len(me) - len(live)) * step),
        "units": dict(collections.Counter(m["kind"] for m in live)), "orders": sum(d["what"] == "order" for d in of["do"]), "spells": dict(collections.Counter(ORDER[d["spell"]].lower() for d in of["do"] if d["what"] == "spell")),
        "by_weapon_and_spell": {k: dict(zip(("hits", "harm", "kills"), v)) for k, v in sorted(deeds.items(), key=lambda d: -d[1][1])}, "fallen_written": sum(1 for r in of["fallen"] for _ in fallen(r)),
        "reach_m": {means(m[1]): m[5:7] for m in of["sums"][-1]["mine"] if len(m) > 6} if of["sums"] else {},
        "killed_by": [f"{'nobody' if d['killer'] < 0 else 'kind %d' % d['killer']}, {means(d['by'])}, {d['far']} m, {d['near'][0]} friends and {d['near'][1]} enemies near" for d in of["died"]],
        "refused": dict(collections.Counter(f"{SKILLS[d['skill']]}: {WHY.get(d['why'], d['why'])}" for d in of["do"] if d["what"] == "refused")),
        "followed": [d["men"] for d in of["do"] if d["what"] == "followed"], "wings_s": round(sum(bool(m.get("wings")) for m in live) * step), "tip": of["page"][-1]["tip"] if of["page"] else None, "marks": (v := of["verdict"][-1]).get("marks") or {"liked": [1, 5, 9][v["fun"]]} if of["verdict"] else None,
        "events": dict(told), "fps": round(sum(fps) / len(fps)), "worst_ms": round(max((s["worst"] for s in of["state"][1:-1]), default=0)),
        "plans": [collections.Counter(PLANS[s["plans"][i]] for s in of["state"] if len(s["plans"]) > i).most_common(3) for i in (0, 3)],
    }


def picture(path, out):
    from PIL import Image, ImageDraw
    rows = read(path); size = rows[0]["size"]; n = 1200; k = n / size
    im = Image.new("RGB", (n, n), (24, 24, 28)); heat = collections.Counter()
    for r in rows:
        if r["k"] == "units":
            for _, team, _, x, z, *_ in men(r):
                heat[int(x * k) // 4, int(z * k) // 4, team] += 1
    d = ImageDraw.Draw(im); top = max(heat.values(), default=1) ** .5
    for x, z in {c[:2] for c in heat}:
        own, foe = (min(1, heat[x, z, t] ** .5 / top * 1.6) for t in (0, 1))
        d.rectangle([x * 4, z * 4, x * 4 + 3, z * 4 + 3], (24 + int(200 * foe), 24 + int(60 * max(own, foe)), 28 + int(210 * own)))
    for name, x, z in rows[0]["flags"]:
        d.ellipse([x * k - 9, z * k - 9, x * k + 9, z * k + 9], outline=(230, 220, 180), width=2); d.text((x * k + 12, z * k - 6), name, (230, 220, 180))
    was = None
    for m in rows:
        if m["k"] == "me":
            at = (m["at"][0] * k, m["at"][2] * k) if "at" in m else None
            if was and at and math.dist(was, at) < 20 * k + 1:
                d.line([was, at], (255, 235, 120), 2)
            if was and not at:
                d.line([was[0] - 6, was[1] - 6, was[0] + 6, was[1] + 6], (255, 80, 60), 3); d.line([was[0] - 6, was[1] + 6, was[0] + 6, was[1] - 6], (255, 80, 60), 3)
            was = at
    im.save(out); print(out)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("files", nargs="*"); a.add_argument("--map"); a.add_argument("--json", action="store_true")
    a = a.parse_args()
    files = a.files or sorted((ROOT / "analytics.local/battles").glob("*.nkb"))
    if a.map:
        picture(files[0], a.map); sys.exit()
    all_ = [s for f in files if (s := sum_up(f))]
    if a.json:
        print("\n".join(map(json.dumps, all_)))
    elif len(all_) == 1:
        print("\n".join(f"{k:15} {v}" for k, v in all_[0].items()))
    else:
        for s in all_:
            print(f"{s['begun']}  {s['map']:5} {s['mode']} {s['race']:10} against {s['enemy']:10} {s['how']:7} {s['minutes']:5} min  kills {s['kills']:3} deaths {s['deaths']:2}  {s['fps']} FPS")
        if all_:
            print(f"{len(all_)} battles, {sum(s['minutes'] for s in all_):.0f} min, won {sum(s['how'] == 'won' for s in all_)}, kills {sum(s['kills'] for s in all_)}, deaths {sum(s['deaths'] for s in all_)}")
        else:
            print("No battles recorded yet.")
