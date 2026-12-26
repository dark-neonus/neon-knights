"""The title: the bell of the dead, the silver boughs of the elves and the white city of the men, first one by one, then all three at once."""
from compose import Piece
import music_human as H, music_elf as E, music_necropolis as N


def title():
    p = Piece(94, 4, "D minor", 31, "Neon Knights"); beat = lambda s, k=1: s.drum("bass", "8...5.6./8..5..6.", k).drum("giant", "7..5..5.", .8 * k)
    s = p.sec("Cm Cm/Eb Dm7b5 Ab", key="C harmonic", dyn=(.6, .72)); s.tune(" | ".join(N.A.split("|")[:4]), "organ_q:0:.7 vlc:-1:.55").pad("organ_q:55:.3:2 vox_low:50:.4:2").bass("cb:0:.6", "1-------").toll(.65, 2).hit("gong", 0, .4)
    s = p.sec("Em D G A Cmaj7 G/B Cmaj7 D", key="E dorian", dyn=(.68, .8)); s.arp("harp:62:.5", 8, "wide", 2.5).tune(" | ".join(E.T4.split("|")[:6]) + "| e:1 f# g:1.5 b:.5 | a:4", "flute_e:0:.72").pad("vln_t:78:.2:2 vla:62:.36:2 vlc:50:.4").counter("solo:75:.4", 2).ost("glock:88:.2", "3....2../..1.....").bass("cb_p:0:.7", "1...5...").hit("belltree", 0, .4)
    s = p.sec(H.Ac.rsplit(" ", 1)[0] + " A7", key="D major", dyn=(.75, .95)); s.tune(H.A.rsplit("|", 1)[0] + "| c#5:3 a4:1", "horns:0:.75").counter("clar:72:.45 oboe:72:.35").pad("vla:62:.42:2 vlc:50:.48").bass("cb:0:.65", "1---5---").drum("timp", "5...3...").drum("snare", "......../......../......../....2.22"); s.swell(.7).roll(2, .6).run("vln:0:.5 flute:0:.45", "a5", 1)
    # drums of war
    s = p.sec("Dm . Bb . Gm . A .", dyn=(.8, 1)); beat(s); s.ost("vlc_s:50:.85 vla_s:62:.65", "1.121.13/1.121.23").bass("cb_s:0:.95 tuba_s:0:.5", "1..1..1.").drum("snare", "3.223.22/3.223.33"); s.tune("a4:.5 d5:1 d:.5 e f:1 e:.5 | g:1 f:.5 e f:2 | bb4:.5 f5:1 f:.5 g bb:1 a:.5 | a:1.5 g:.5 f:2 | d:.5 g:1 g:.5 a bb:1 a:.5 | bb:1 c6:.5 d bb5:2 | a:1 g:.5 f e:1 c# | e:4", "tpts:0:.85 horns:-1:.75").stab("tbn_s:51:.6:3", "8..8..6."); s.hit("crash", 0, .7).fill("snare", 4, .85).swell(.85).run("vln:0:.65 clar:0:.5 flute:0:.5", "a5", 2)
    # three themes at once: the city in the brass, the boughs in strings and flutes, the bell in the low brass
    s = p.sec("Dm Gm/Bb Dm/A A Bb Gm Em7b5,A7 Dm", dyn=(1.02, 1.06)); beat(s); s.tune("a4:1 d5:1.5 e:.5 f:1 | g:1.5 f:.5 e:1 d | f:1.5 e:.5 d:1 a4 | e5:3 a4:1 | bb4:1 f5:1.5 e:.5 d:1 | bb4:1 d5 g:1.5 f:.5 | e:1 f:.5 g a:1 c#5 | d5:3 r:1", "tpts:0:.95 horns:0:.9"); s.line("r:.5 a5 d6 e f:1 e:.5 d | bb5:.5 d6 g f d:1 bb5 | a:.5 d6 f e d:1 a5 | c#6:1.5 b5:.5 a:2 | d6:.5 f d bb5 f:1 bb | d6:.5 bb5 g a bb:1 d6 | g:.5 f e d c#:1 e | f:1 d a5:2", "vln:0:.85 flute:0:.55"); s.line("d3:3 c#:1 | d:2 g | f:3 d:1 | e:2 c# | d:3 bb2:1 | g3:2 bb | bb:2 a | d:4", "tbns:0:.8 tuba:-1:.5").pad("vox:65:.4:3 vla:60:.42:2").bass("cb:0:.9", "1---5---").toll(.6, 2).drum("timp", "8..5..8.").drum("snare", "4.334.33/4.334.44"); s.hit("crash", 0, .95).hit("gong", 0, .4).hit("crash", 4, .7).fill("snare", 2, .9)
    s = p.sec("Bb C Am Dm Gm C7 F A7", dyn=(1, .92)); beat(s, .9); s.tune(H.X, "vln:0:1 vla:-1:.65 flute:0:.5").under("horns:0:.65").counter("vlc:52:.72 bsn:52:.45").pad("tbns:52:.48:3 vox:66:.3:3").bass("cb:0:.85 tuba:0:.5", "1---5-w-").arp("harp:62:.42", 8, "wide").drum("timp", "7...5..."); s.hit("crash", 0, .7).swell(.85).roll(2, .8).run("vln:0:.65 flute:0:.5 clar:0:.5", "a5", 2, 6)
    s = p.sec(H.Ac, key="D major", dyn=(1.1, 1.12)); beat(s, 1.1); s.tune(H.A, "tpts:0:1 horns:0:.95 vln:1:.85 tbn:-1:.6").under("tpt:0:.6").counter("clar:75:.55 oboe:75:.55 vla:63:.6").pad("vox:68:.5:3 tbns:54:.58:3 organ:55:.3:3").bass("cb:0:.95 vlc:0:.8 tuba:0:.7", "1---5-w-").drum("timp", "8..58.5.").drum("snare", "5.334.33/5.335.55").arp("harp:62:.45", 8, "wide").toll(.6, 2); s.hit("crash", 0, 1).hit("gong", 0, .45).hit("crash", 2, .6).hit("crash", 4, .85).hit("crash", 6, .6)
    s = p.sec("Bb Gm/Bb D . Fm G", key="D major", dyn=(.95, .6)); s.tune("d5:1 f bb:1.5 a:.5 | g:2 bb | a:4 | r:4 | c5:1 f ab:1.5 g:.5 | g:3 r:1", "horns:0:.7 vla:0:.5").pad("vln:73:.4:2 vlc:50:.5 vox:66:.35:3").bass("cb:0:.75", "1-------").toll(.5, 2).drum("timp", "7......./5......."); s.hit("crash", 0, .7).hit("crash", 2, .5)
    return p


PIECES = {"X-T10": (title, "Neon Knights: title theme", 2.8)}
