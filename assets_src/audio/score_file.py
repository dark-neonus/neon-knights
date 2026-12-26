"""The notes of a piece and its LMMS project: the .mmpz is the source that is played; it can be opened and changed in LMMS.
Every track carries nk="instrument[ front]"; in LMMS it sounds through vsco.sf2 (made by soundfont.py from the same recordings)."""
import os, zlib, struct
import xml.etree.ElementTree as ET
import numpy as np
TICK = 48  # ticks a beat
SF2 = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "vsco", ".ready", "vsco.sf2"))


class Track:
    def __init__(self, who, front=False, role="harmony"): self.who, self.front, self.role, self.notes, self.points, self.voices = who, front, role, [], [], 1

    def level(self, beat): return float(np.interp(beat, *zip(*self.points))) if self.points else 1.0

    def moves(self, a, b): return abs(self.level(a) - self.level(b)) > .03 or abs(self.level(a) - self.level((a + b) / 2)) > .03

    def curve(self, start): x, y = zip(*self.points); return x, np.array(y) / max(start, .05)

    def count(self):
        """One voice or many: only a line of single notes is played legato."""
        n = sorted(self.notes); self.voices = 2 if sum(b[0] < a[0] + a[2] * .7 for a, b in zip(n, n[1:])) > len(n) * .08 else 1


class Score:
    def __init__(self, bpm, beats, bar): self.bpm, self.beats, self.bar, self.tracks, self.parts = bpm, beats, bar, [], []


def save(score, path, title=""):
    from orchestra import KIT, DRUM
    names = list(KIT) + list(DRUM); root = ET.Element("lmms-project", version="1.0", creator="LMMS", creatorversion="1.2.2", type="song")
    six = score.bar == 3 and getattr(score, "six", False); ET.SubElement(root, "head", bpm=str(score.bpm), mastervol="100", masterpitch="0", timesig_numerator="6" if six else str(score.bar), timesig_denominator="8" if six else "4")
    song = ET.SubElement(root, "song", nk_title=title, nk_parts=" ".join(f"{a:g}:{b:g}" for a, b in score.parts), nk_beats=f"{score.beats:g}"); box = ET.SubElement(song, "trackcontainer", type="song"); autos = []; barlen = int(score.bar * TICK)
    for n, t in enumerate(score.tracks):
        if not t.notes: continue
        base = KIT[t.who][5] if t.who in KIT else DRUM[t.who][3] if t.who in DRUM else .5; pan = KIT[t.who][2] if t.who in KIT else DRUM[t.who][1] if t.who in DRUM else 0
        tr = ET.SubElement(box, "track", {"muted": "0", "solo": "0", "type": "0", "name": f"{t.who}{' tune' if t.front else ''}", "nk": t.who + (" front" if t.front else ""), "mcp-role": t.role})
        it = ET.SubElement(tr, "instrumenttrack", pan=str(int(pan * 100)), basenote="57", fxch="0", usemasterpitch="1", pitch="0", pitchrange="1"); ET.SubElement(it, "vol", id=str(9000 + n), value=f"{100 * base:.1f}")
        if t.who == "synth": ET.SubElement(ET.SubElement(it, "instrument", name="tripleoscillator"), "tripleoscillator", modalgo1="2", modalgo2="2", wavetype0="0", vol0="33", coarse0="0", wavetype1="1", vol1="12", coarse1="0", finel1="-6", finer1="7", wavetype2="0", vol2="20", coarse2="-12", finel2="-3", finer2="4"); ET.SubElement(ET.SubElement(it, "eldata", fwet="1", ftype="0", fcut="900", fres="0.5"), "elvol", amt="1", att="0.45", hold="0", dec="0.5", sustain="0.9", rel="0.5")
        else: k = names.index(t.who); ET.SubElement(ET.SubElement(it, "instrument", name="sf2player"), "sf2player", src=SF2, bank="0", patch=str(k), gain="1", reverbOn="1", reverbRoomSize="0.7", reverbDamping="0.3", reverbWidth="1", reverbLevel="0.35", chorusOn="0")
        notes = sorted((round(a * TICK), m, max(round(d * TICK), 1), v) for a, m, d, v in t.notes); at = 0
        while at < len(notes): # clips of 8 bars
            start = notes[at][0] // (8 * barlen) * 8 * barlen; pat = ET.SubElement(tr, "pattern", name="", pos=str(start), type="1", steps="16", muted="0", len=str(8 * barlen))
            while at < len(notes) and notes[at][0] < start + 8 * barlen: a, m, d, v = notes[at]; ET.SubElement(pat, "note", key=str(m - 12), pos=str(a - start), len=str(d), vol=str(int(np.clip(round(v * 100), 1, 200))), pan="0"); at += 1
        if t.points: autos.append((n, t, base))
    if autos:
        for n, t, base in autos:
            tr = ET.SubElement(box, "track", muted="0", solo="0", type="5", name=f"{t.who} strength"); ET.SubElement(tr, "automationtrack"); pat = ET.SubElement(tr, "automationpattern", name="strength", pos="0", len=str(round(score.beats * TICK)), prog="1", tens="1", mute="0", nk=str(n))
            for a, v in t.points: ET.SubElement(pat, "time", pos=str(round(a * TICK)), value=f"{100 * base * v:.2f}")
            ET.SubElement(pat, "object", id=str(9000 + n))
    ET.indent(root, " "); raw = b'<?xml version="1.0"?>\n<!DOCTYPE lmms-project>\n' + ET.tostring(root); os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(struct.pack(">I", len(raw)) + zlib.compress(raw, 9) if path.endswith("z") else raw)


def load(path):
    raw = open(path, "rb").read(); root = ET.fromstring(zlib.decompress(raw[4:]) if path.endswith("z") else raw); head, song = root.find("head"), root.find("song"); num, den = int(head.get("timesig_numerator")), int(head.get("timesig_denominator"))
    s = Score(float(head.get("bpm")), float(song.get("nk_beats")), num * 4 / den); s.title = song.get("nk_title", ""); s.parts = [tuple(map(float, p.split(":"))) for p in song.get("nk_parts", "").split()]; ids = {}
    for tr in song.find("trackcontainer").findall("track"):
        if tr.get("type") == "0" and tr.get("nk") and tr.get("muted") != "1":
            w = tr.get("nk").split(); t = Track(w[0], len(w) > 1, tr.get("mcp-role")); vol = tr.find("instrumenttrack/vol"); ids[vol.get("id")] = (t, float(vol.get("value"))); s.tracks.append(t)
            for p in tr.findall("pattern"):
                if p.get("muted") == "1": continue
                for n in p.findall("note"): t.notes.append(((int(p.get("pos")) + int(n.get("pos"))) / TICK, int(n.get("key")) + 12, int(n.get("len")) / TICK, int(n.get("vol")) / 100))
            t.count()
    for p in song.iter("automationpattern"):
        o = p.find("object")
        if o is not None and o.get("id") in ids: t, base = ids[o.get("id")]; t.points = [((int(p.get("pos")) + int(x.get("pos"))) / TICK, float(x.get("value")) / base) for x in p.findall("time")]
    return s
