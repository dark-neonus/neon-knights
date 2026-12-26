"""Music of the dead: organ, low strings, a wordless choir's colour, tolling bell, bones, a restless fiddle; a land where nothing grows. Theme "The Bell Below": a half step that cannot rest, then a fall into the tritone."""
from compose import Piece

A = "c5:3 b4:1 | c5:2 eb | d:3 c:1 | ab4:4 | g:1.5 ab:.5 b:2 | c5:2 f# | g:3 f:1 | eb:2 d"
Ac = "Cm Cm/Eb Dm7b5 Ab G F#dim7 Cm/G Ab,G"
B = "g5:2 ab:1 g | f#:3 eb:1 | f:2 g:1 f | e:3 c:1 | db:1.5 eb:.5 f:1 ab | g:2 eb:1 c | d:1 eb f# a | g:4"
Bc = "Cm F#dim7 Fm C/E Db Cm/Eb D7 G"
W = "c5:.5 c b4 c5 eb:1 c:.5 eb | d:.5 d c d f:1 d | eb:.5 g:1 f#:.5 g:1 ab:.5 g | f#:1.5 eb:.5 c:2 | db:.5 f:1 e:.5 f:1 ab:.5 f | eb:.5 g:1 f#:.5 g:1 eb | d:1 ab5 g f | b4:3 g:1"
Wc = "Cm Dm7b5 Cm/Eb F#dim7 Db Cm/Eb Dm7b5 G"
LOWS = "vlc_s:0:.9 cb_s:0:.95"


def town():
    p = Piece(72, 4, "C harmonic", 21, "Necropolis: The Bell Below")
    s = p.sec("Cm . Dbmaj7 G", dyn=(.55, .65)); s.toll(.6, 2).pad("organ_q:55:.35:3 vox_low:50:.35:2").bass("cb:0:.55", "1-------").hit("gong", 0, .3); s.line("r:4 | r:4 | r:1 c5:.5 db:.5 f:1 ab | g:3 r:1", "clar:-1:.5")
    s = p.sec(Ac, dyn=(.65, .72)); s.tune(A, "organ_q:0:.75 vla:0:.45").pad("organ_q:55:.32:2 vlc:46:.45").bass("cb:0:.6 organ_q:0:.4", "1-------").toll(.45, 4).ost("harp:58:.35", "1..2..3.")
    s = p.sec(Ac, dyn=(.72, .85)); s.tune(A, "vlc:0:.8 bsn:0:.45").counter("vla:63:.5").pad("vox:64:.32:3 organ_q:55:.28:2").bass("cb:0:.65", "1---5---").ost("harp:60:.4", "12321232").drum("bass", "5......./4...3..."); s.swell(.5)
    s = p.sec(Bc, dyn=(.85, .92)); s.tune(B, "solo:0:.85").under("clar:0:.5").counter("vlc:52:.6").pad("vla:60:.42:2 vox:64:.3:2").bass("cb:0:.7", "1---5---").ost("harp:60:.42", "12321232").drum("timp", "5......./5...4..."); s.swell(.7).roll(1, .65).run("solo:0:.6 clar:0:.45", "c6", 1, 6)
    s = p.sec(Ac, dyn=(1, 1.05)); s.tune(A, "organ:0:.8 vln:0:.85 horns:0:.75").counter("vla:63:.6 clar:75:.4").pad("organ:55:.4:3 vox:64:.45:3 tbns:51:.5:3").bass("organ:0:.6 cb:0:.85 tuba:0:.65", "1-------/1---5-w-").drum("timp", "8...5.5.").drum("bass", "8.......").toll(.6, 2); s.hit("crash", 0, .7).hit("gong", 0, .5).hit("gong", 4, .4)
    s = p.sec("Fm C/E Ebm Bb/D Dbmaj7 Fm/C G7/B G7", dyn=(.72, .6)); s.tune("ab4:1 c5 f:1.5 g:.5 | e:3 c:1 | gb:1 eb bb4:1 eb5 | d:3 bb4:1 | f5:1.5 c:.5 ab4:1 db5 | c:2 ab4 | b4:1 d5 f:1.5 ab:.5 | g:4", "oboe:0:.68").under("bsn:0:.45").pad("vln_t:72:.24:2 vla:60:.36:2 vlc:47:.42").bass("cb_p:0:.7", "1...5...").ost("harp:58:.34", "1..2..3."); s.toll(.35, 4, 3)
    s = p.sec("Cm . Dbmaj7 . Cm G", dyn=(.62, .52)); s.pad("organ_q:55:.34:3 vox_low:50:.32:2").bass("cb:0:.5", "1-------").toll(.5, 2); s.tune("r:4 | r:2 g4:1 c5 | f:3 c:1 | ab4:4 | g:1.5 ab:.5 b:2 | b:4", "solo:0:.5")
    return p


def battle():
    p = Piece(156, 4, "C harmonic", 22, "Necropolis battle: Dance of Bones"); bone = lambda s, k=1: s.drum("snare", "4.224.22/4.224.44", .75 * k).drum("bass", "8...5.6./8..5..6.", k).ost("xylo:74:%.2f" % (.4 * k), "1.21..3./1.2.3.21")
    s = p.sec("Cm . . . Db . G .", dyn=(.55, .95)); s.ost("solo_s:67:.8 vla_s:60:.6", "1n1.21.1/1n1.2n21").drum("log", "4..4..4.").drum("bass", "6......./6...4...").toll(.6, 2); s.line("r:4 | r:4 | g3:2 c4:2 | b3:3 c4:1 | db:4 | f:2 ab | g:4 | b:4", "tbns:0:.6 bsn:0:.4").swell(.7).fill("snare", 2, .8)
    s = p.sec(Wc, dyn=(.9, .94)); bone(s, .9); s.tune(W, "solo:0:1 clar:0:.4").ost("vla_s:60:.6", ".22.22.2/.22.2222").bass("vlc_p:0:.8 cb_s:0:.9", "1..15.1.").hit("gong", 0, .35)
    s = p.sec(Wc, dyn=(.97, 1.02)); bone(s); s.tune(W, "vln:0:.95 oboe:0:.5 clar:0:.5").counter("horns:58:.7").ost("vla_s:60:.6 vlc_s:48:.75", "1n1.21.1/1n1.2121").bass("cb_s:0:.95 tuba_s:0:.5", "1..15.1.").drum("timp", "8..58.5.").stab("tbn_s:51:.55:3", "8.....7."); s.hit("crash", 0, .75).run("vln:0:.55 clar:0:.45 flute:0:.4", "g5", 2)
    s = p.sec(Bc, dyn=(1, 1)); bone(s, .85); s.tune(B, "tpts:0:.75 horns:0:.85 vla:0:.5").counter("vln:77:.75 flute:77:.4").pad("organ:55:.4:3 vox:64:.35:3").bass("cb:0:.85 tuba:0:.55 organ:0:.45", "1---5---/1---5-w-").ost("vlc_s:48:.6", "1.121.12").drum("timp", "8...5.5."); s.hit("crash", 0, .8).hit("crash", 4, .5)
    # low things move: bassoon, tuba and bones; the fiddle laughs back
    s = p.sec("Fm . Cm . Gb . G .", dyn=(.75, .95)); s.tune("f3:.5 f e f ab:1 f:.5 ab | c4:1 b3:.5 c4 ab3:2 | c3:.5 c b2 c3 eb:1 c:.5 eb | g:1 f#:.5 g eb:2 | gb3:.5 gb f gb bb:1 gb:.5 bb | db4:1 c:.5 db bb3:2 | g3:.5 g f# g b:1 g:.5 b | d4:1 f:1 ab:2", "bsn:0:.85 tuba:0:.55 vlc:0:.75"); s.line("r:4 | r:2 c6:.5 b5 c6 ab5 | r:4 | r:2 g5:.5 f# g eb | r:4 | r:2 bb5:.5 a bb gb | r:4 | r:1 f5:.5 ab b d6 f:1", "solo:0:.8 picc:1:.35").drum("bass", "7...5...").drum("log", "4.44.4.4").ost("xylo:74:.35 harp:60:.4", "1..2..3.").bass("cb_p:0:.9", "1...5...").pad("vln_t:75:.28:2"); s.swell(.6)
    s = p.sec("Fm C/E Ebm Bb/D Db Cm Dm7b5 G", dyn=(.95, 1.03)); bone(s); s.tune("ab5:1.5 g:.5 f:1 c | e:1.5 f:.5 g:2 | gb:1.5 f:.5 eb:1 bb4 | d5:1.5 eb:.5 f:2 | f:1 ab db6:1.5 c:.5 | c:1 g5 eb:2 | f:1 ab c6:1 ab5 | g:2 b", "vln:0:.95 oboe:0:.45 vla:-1:.6").under("horns:0:.6").counter("vlc:52:.68").bass("cb_s:0:.9 tuba:0:.5", "1..15.1w").pad("tbns:52:.45:3").drum("timp", "7..5..5.").ost("vla_s:60:.45", "1.231.23"); s.hit("crash", 0, .7).fill("snare", 2, .8)
    # the bell theme: a chorale of brass and organ over the dance
    s = p.sec(Ac, dyn=(1.02, 1.05)); bone(s); s.tune(A, "tbns:0:.95 horns:0:.9 organ:0:.55 tuba:-1:.5").ost("vln_s:74:.75 vla_s:62:.6", "1n1.21n1/2n2.32.1").pad("vox:65:.45:3").bass("cb_s:0:.95 vlc_s:0:.7", "1..11.1.").drum("timp", "8..5..8.").toll(.7, 2); s.hit("crash", 0, .9).hit("gong", 0, .5).hit("crash", 4, .6)
    s = p.sec("Cm . Dbmaj7 . Cm . Dbmaj7 G", dyn=(.55, .55)); s.pad("vox_low:50:.4:2 vln_t:74:.28:2 organ_q:55:.3:2").toll(.6, 2).drum("bass", "4......."); s.tune("r:1 c6:1 b5 c6 | g:3 eb:1 | f:2 db | ab4:4 | r:1 c6:1 b5 c6 | eb:3 c:1 | db:2 ab5 | g:4", "solo:0:.8").ost("xylo:74:.25", "1......./....2...").bass("cb_p:0:.7", "1.......")
    s = p.sec("Cm Cm/Bb Ab G Fm Fm/Eb D7 G7", dyn=(.55, 1.08)); s.ost("vlc_s:48:.85 vla_s:60:.7", "1n1.11.1/1n1.1n11").drum("snare", "2.222.22/2.222222/3.333333/44444444").drum("bass", "6...6.../6.6.6.6."); s.line("g4:4 | c5:4 | eb5:4 | d5:4 | f5:4 | ab5:4 | a5:4 | b5:4", "vln:0:.65 vla:-1:.5 horns:-1:.5").pad("vox_low:50:.45:2").bass("cb_s:0:.9", "1.1.1.1.").toll(.5, 2); s.swell(.95).roll(2, .85).fill("snare", 4, .9, 6).run("vln:0:.65 clar:0:.55 flute:0:.5 picc:1:.35", "db6", 2, 6)
    s = p.sec(Wc, up=1, dyn=(1.06, 1.06)); bone(s, 1.1); s.tune(W, "vln:0:1 tpts:0:.75 solo:1:.5").under("oboe:0:.5 clar:0:.5").counter("horns:58:.8 tbn:58:.5").ost("vla_s:60:.6 vlc_s:48:.8", "1n1.21.1/1n1.2121").bass("cb_s:0:.95 tuba_s:0:.6", "1..15.1.").pad("organ:55:.35:3").drum("timp", "8..58.5."); s.hit("crash", 0, 1).hit("crash", 4, .7)
    s = p.sec(Bc, up=1, dyn=(1.08, 1.1)); bone(s, 1.05); s.tune(B, "tpts:0:.95 horns:0:.9 vln:0:.9").under("tpt:0:.55").counter("vlc:53:.75 tbn:53:.6").pad("organ:56:.5:3 vox:66:.5:3").bass("cb:0:.9 tuba:0:.65 organ:0:.55", "1---5---/1---5-w-").ost("vla_s:62:.55", "12321232").drum("timp", "8...5.6.").toll(.6, 2); s.hit("crash", 0, 1).hit("gong", 0, .6).hit("crash", 4, .8).fill("snare", 4, .95)
    s = p.sec("Cm Ab Fm Db Cm/G G Cm G", dyn=(1, .6)); bone(s, .8); s.tune("c5:.5 c b4 c5 eb:1 g | ab:1 g:.5 ab eb:2 | f:.5 f e f ab:1 c6 | db:1 c:.5 db ab5:2 | g:.5 g f# g c6:1 g5 | b:1 ab:.5 g f:1 d | eb:1.5 d:.5 c:2 | b4:4", "solo:0:.9 vla:0:.5 clar:0:.4").bass("vlc_p:0:.8 cb_s:0:.85", "1..15.1.").ost("vla_s:60:.45", ".22.22.2").stab("tbn_s:51:.5:3", "7......."); s.hit("crash", 0, .7).toll(.4, 4)
    return p


def siege():
    p = Piece(108, 4, "C minor", 23, "Necropolis siege: The Dead Do Not Tire"); ham = lambda s, k=1: s.drum("giant", "9...7.7./9...7.76", k).drum("bass", "9..5..8.", k).drum("anvil", "....5...", k)
    s = p.sec("Cm . Db . Cm . F#dim7 G", dyn=(.6, .9)); ham(s, .8); s.bass(LOWS, "1.1.1..1/1.1.1.11").toll(.7, 2).ost("piano:36:.55", "1......."); s.line("c4:4 | b3:2 c4 | db:4 | c4:2 db | c4:4 | eb:4 | f#:4 | g:4", "tbns:0:.7 vox_low:0:.4").pad("vln_t:70:.25:2").swell(.7).hit("gong", 0, .5)
    s = p.sec(Ac, dyn=(.93, .98)); ham(s); s.tune(A, "tbns:0:.9 horns:0:.85 tuba:-1:.6").ost("vlc_s:48:.85 vla_s:60:.65", "1n1.1121/1n1.2121").bass("cb_s:0:.95", "1..11.1.").pad("vox:64:.38:3 organ_q:55:.3:2").drum("snare", "..3...33/..3.3333"); s.hit("crash", 0, .75)
    s = p.sec(Bc, dyn=(.98, 1.03)); ham(s); s.tune(B, "vln:0:.95 tpt:0:.6 oboe:0:.4").under("horns:0:.7").counter("vlc:52:.72 bsn:52:.45").pad("organ:55:.42:3 vox:64:.35:2").bass("cb:0:.9 tuba:0:.6 organ:0:.45", "1---5---/1---5-w-").ost("vla_s:60:.5", "12321232").drum("timp", "8..5..5."); s.hit("crash", 0, .85).fill("snare", 2, .8)
    s = p.sec("Cm . Bbm . Abm . G .", key="C phrygian", dyn=(.85, 1)); ham(s, 1.05); s.tune("c4:.5 c:1 b3:.5 c4:2 | eb:1.5 d:.5 c:2 | bb3:.5 bb:1 a:.5 bb:2 | db4:1.5 c:.5 bb3:2 | ab3:.5 ab:1 g:.5 ab:2 | cb4:1.5 bb3:.5 ab:2 | g3:.5 g:1 f#:.5 g:2 | b3:1 d4 f ab", "tbns:0:.95 tuba:-1:.7 bsn:0:.5"); s.line("r:2 g5:.5 ab g f# | g:2 r | r:2 f5:.5 gb f e | f:2 r | r:2 eb5:.5 fb eb d | eb:2 r | r:2 d5:.5 eb d c# | d:1 f ab b", "solo:0:.85 clar:0:.5").bass("cb_s:0:.95 vlc_s:0:.8", "1.1.1..1").pad("vln_t:74:.3:2 vox_low:50:.4:2").toll(.6, 2).swell(.75)
    s = p.sec("Fm C/E Ebm Bb/D Db Ab/C G7/B G7", dyn=(1, .85)); ham(s, .9); s.tune("c5:1 f ab:1.5 g:.5 | g:2 e:1 c | bb4:1 eb5 gb:1.5 f:.5 | f:2 d:1 bb4 | ab4:1 db5 f:1.5 eb:.5 | eb:2 c:1 ab4 | b4:1 d5 g:1.5 f:.5 | f:2 d", "vln:0:.95 vla:-1:.7").counter("horns:57:.68").pad("vox:64:.42:3 tbns:51:.45:3").bass("cb:0:.85 tuba:0:.5", "1---1-w-").ost("vlc_s:48:.65", "1.231.23").drum("timp", "7...5..."); s.hit("crash", 0, .7)
    s = p.sec("Cm . Dbmaj7 . Cm . G .", dyn=(.55, .58)); s.drum("bass", "7...4...").drum("log", "....3..3").toll(.65, 2).pad("organ_q:55:.36:3 vox_low:50:.4:2"); s.tune("r:2 g4:1 c5 | b4:3 c5:1 | db:2 ab4 | r:4 | r:2 g4:1 c5 | f#:3 eb:1 | d:2 b4 | g4:4", "solo:0:.75").bass("cb_p:0:.8", "1.....1.").hit("bow", 2, .4).hit("bow", 6, .4)
    s = p.sec("Cm Cm/Bb Ab Ab/Gb Fm Db D7 G", dyn=(.6, 1.08)); ham(s, .9); s.ost("vlc_s:48:.88 vla_s:60:.7", "1n1.1n11/1n111n11").bass("cb_s:0:.95", "1.1.1.1."); s.line("c5:4 | eb5:4 | eb5:4 | ab5:4 | ab5:4 | f5:4 | f#5:4 | b5:4", "vln:0:.65 vla:-1:.6 horns:-1:.6").drum("snare", "2.222.22/2.222222/3.333333/44444444").pad("vox_low:50:.45:2").stab("tpt_s:65:.5:3", "......../......../......7./..7..7.7"); s.swell(.95).roll(2, .9).fill("snare", 4, .9, 6)
    s = p.sec(Ac, up=2, dyn=(1.08, 1.1)); ham(s, 1.1); s.tune(A, "organ:0:.8 tpts:0:.95 horns:0:.95 tbns:-1:.8").counter("vln:75:.85 clar:75:.5 flute:75:.4").pad("organ:57:.5:3 vox:66:.5:3").bass("organ:0:.6 cb_s:0:.95 tuba:0:.7", "1...1...").ost("vla_s:62:.65 vlc_s:50:.8", "1n1.1121/1n1.2121").drum("snare", "5.335.33/5.335.55").drum("timp", "8..5..8.").toll(.8, 2); s.hit("crash", 0, 1).hit("gong", 0, .7).hit("crash", 4, .8)
    s = p.sec("Cm Ab Db G/D Cm F#dim7 G .", dyn=(1, .65)); ham(s, .9); s.bass(LOWS + " tuba_s:0:.5", "1.1.1..1"); s.tune("c5:1.5 b4:.5 c5:1 eb | c:3 ab4:1 | db5:1.5 c:.5 db:1 f | d:3 b4:1 | c5:1.5 b4:.5 c5:1 g | f#:3 eb:1 | d:4 | b4:4", "vln:0:.8 horns:0:.75").pad("vox:64:.35:3").toll(.5, 2).stab("tbn_s:49:.6:3", "8......./......7."); s.hit("crash", 0, .7)
    return p


def march():
    p = Piece(84, 4, "C minor", 24, "Necropolis march: The Long Column"); T = "g4:1 c5 d:.75 eb:.25 d:1 | c:1.5 b4:.5 c5:2 | g4:1 eb5 f:.75 gb:.25 f:1 | eb:1.5 d:.5 eb:2 | ab:1 g:.75 f:.25 eb:1 c | g:1 f:.75 eb:.25 d:1 b4 | c5:1 eb f# a | g:3 g4:1"; Tc = "Cm Cm Cm/Eb Cm Fm/Ab G/B F#dim7 Cm,G"
    tread = lambda s, k=1: s.drum("bass", "9...6...", k).drum("snare", "....4....33.4.33/....4....33.4444", .7 * k).drum("timp", "7...5...", k)
    s = p.sec("Cm . Ab G", dyn=(.6, .75)); tread(s, .8); s.bass("cb_s:0:.85 bsn_s:0:.6", "1...5...").toll(.6, 2).hit("gong", 0, .4); s.pad("vox_low:50:.4:2").swell(.4)
    s = p.sec(Tc, dyn=(.78, .84)); tread(s, .9); s.tune(T, "bsn:0:.75 clar:-1:.6").bass("cb_s:0:.85 tuba_s:0:.6", "1...5...").pad("vox_low:50:.4:2").ost("xylo:72:.28", "..1...2.").toll(.45, 4)
    s = p.sec(Tc, dyn=(.92, 1)); tread(s); s.tune(T, "horns:0:.9 vlc:0:.7").counter("vln:74:.62 oboe:74:.4").pad("organ_q:55:.45:3 tbn:50:.4:2").bass("cb:0:.8 tuba:0:.6", "1---5---").ost("vla_s:60:.45", "1.1.2.1.").toll(.5, 4); s.hit("crash", 0, .6).swell(.6)
    s = p.sec("Ab Eb/G Fm C/E Db Cm/Eb D7 G", dyn=(.9, .8)); tread(s, .85); s.tune("eb5:1.5 f:.5 eb:1 c | bb:1.5 ab:.5 g:2 | ab:1.5 g:.5 f:1 c | e:1.5 f:.5 g:2 | f:1 ab db6:1.5 c:.5 | c:1 g5 eb:2 | f#:1.5 g:.5 a:1 c6 | b5:2 g", "solo:0:.9").under("clar:0:.5 vla:0:.45").counter("vlc:52:.6").pad("vox:64:.35:3").bass("cb:0:.75", "1---5-w-").ost("harp:60:.4", "12321232"); s.swell(.75).roll(1, .7)
    s = p.sec(Tc, up=2, dyn=(1.05, 1.08)); tread(s, 1.1); s.tune(T, "tpts:0:.9 vln:0:.85 organ:0:.6 tbns:-1:.75").under("horns:0:.7").pad("organ:55:.45:3 vox:65:.45:3").bass("cb:0:.9 tuba:0:.7 organ:0:.5", "1---5---").ost("vla_s:62:.55 vlc_s:50:.6", "1.121.12").toll(.7, 2); s.hit("crash", 0, .9).hit("gong", 0, .6).hit("crash", 4, .7)
    s = p.sec("Cm . Ab . Dm7b5 G", dyn=(.8, .6)); tread(s, .8); s.bass("cb_s:0:.85 bsn_s:0:.6", "1...5...").pad("vox_low:50:.4:2 vla_t:62:.28").toll(.5, 2); s.tune("r:4 | r:1 g4 c5:.75 d:.25 eb:1 | c:4 | r:1 ab4 c5:.75 d:.25 eb:1 | f:2 ab | g:3 r:1", "horn_m:0:.65")
    return p


def day():
    p = Piece(54, 4, "C phrygian", 25, "Dead land by day: Ash and Wind")
    s = p.sec("Cm . Dbmaj7 .", dyn=(.6, .62)); s.pad("synth:43:.4:2 vlc:46:.36 vln_t:79:.16:2").hit("bow", 0, .35).hit("bow", 3, .3).toll(.35, 4); s.line("r:4 | r:4 | r:2 ab4:1 g | c5:4", "horn_m:0:.42")
    s = p.sec("Cm Dbmaj7 Cm/Eb Ab Fm G", key="C harmonic", dyn=(.64, .7)); s.pad("vla:58:.32:2 vlc:46:.38 synth:48:.3:2").bass("cb:0:.42", "1-------"); s.tune("c5:3 b4:1 | c5:2 ab4 | g4:1.5 ab:.5 g:1 eb | c4:4 | r:1 f4 ab:1.5 c5:.5 | b4:4", "clar:0:.58").ost("harp:55:.28", "1.....2.")
    s = p.sec("Ab . F#dim7 . Cm/G . Dm7b5 G", key="C harmonic", dyn=(.68, .74)); s.pad("vox:63:.28:3 vlc:46:.38 vla_t:60:.18").bass("cb:0:.42", "1-------"); s.tune("r:2 c5:1 eb | ab:3 g:1 | f#:2 eb | r:4 | r:2 g5:1 c6 | b:3 g:1 | f:2 d | b4:4", "solo:0:.6").hit("ride", 2, .2).toll(.3, 4, 2)
    s = p.sec("Bbm . Gb . Ebm/Gb . F .", key="Bb minor", dyn=(.66, .7)); s.pad("vln_t:77:.18:2 vlc:46:.38:2 synth:46:.35:2"); s.tune("r:4 | f4:1 bb db5:1.5 c:.5 | bb4:3 gb:1 | r:4 | r:1 bb4 eb5:1.5 db:.5 | bb4:3 gb:1 | f:2 a4 | r:4", "bsn:0:.6"); s.line("r:4 | r:4 | r:4 | r:1 bb5 a bb | r:4 | r:4 | r:4 | r:2 c6:1 a5", "oboe:0:.32").hit("bow", 0, .3).hit("bow", 6, .3).hit("gong", 4, .2)
    s = p.sec("Cm Cm/Eb Dm7b5 Ab G F#dim7 Cm/G G", key="C harmonic", dyn=(.74, .7)); s.tune(A.rsplit("|", 1)[0] + "| g4:4", "vlc:0:.62").pad("vla:60:.34:2 organ_q:55:.22:2 vox:64:.2:2").bass("cb:0:.45", "1-------").toll(.35, 4).ost("harp:55:.26", "1.....2.")
    s = p.sec("Cm . Dbmaj7 . Cm .", dyn=(.6, .52)); s.pad("synth:43:.4:2 vlc:46:.34 vln_t:79:.15:2").hit("bow", 1, .3).toll(.3, 4, 2); s.line("r:4 | r:4 | r:1 f5:1 ab:2 | g:3 r:1 | r:4 | r:4", "flute_e:0:.32")
    return p


def night():
    p = Piece(50, 4, "D harmonic", 26, "Dead land by night: What Sleeps Beneath")
    s = p.sec("Dm . . .", dyn=(.6, .62)); s.pad("synth:45:.42:2 cb:33:.4 organ_q:50:.24:2").toll(.45, 4).hit("gong", 2, .22); s.line("r:4 | r:2 a3:1 bb | a:4 | r:4", "vox_low:0:.45")
    s = p.sec("Dm Ebmaj7 Dm/F Bb Gm A", dyn=(.64, .7)); s.tune("d5:3 c#:1 | d:2 bb4 | a4:1.5 bb:.5 a:1 f | d4:4 | r:1 g4 bb:1.5 d5:.5 | c#:4", "organ_q:0:.6").pad("vox:62:.3:3 vox_low:48:.36:2").bass("cb:0:.42", "1-------")
    s = p.sec("Bb . G#dim7 . Dm/A . Em7b5 A", dyn=(.66, .72)); s.pad("vlc:46:.38:2 vla:58:.3 synth:46:.32:2").ost("piano:50:.28 harp:50:.26", "1...2.../3......."); s.tune("r:4 | d4:1 f bb:1.5 a:.5 | g#:3 f:1 | r:4 | r:1 a4 d5:1.5 c#:.5 | f:3 d:1 | bb4:2 g | a4:4", "vla:0:.6").toll(.3, 8, 4).hit("bow", 3, .3)
    s = p.sec("Cm . Ab . Fm . G A", key="C harmonic", dyn=(.68, .62)); s.pad("vox:63:.32:3 vln_t:78:.16:2 organ_q:50:.24:2").bass("cb:0:.42", "1-------"); s.tune("r:2 g5:1 ab | g:3 f#:1 | g:2 eb | r:4 | r:2 c5:1 f | ab:3 g:1 | b4:4 | c#5:4", "solo:0:.52").hit("gong", 0, .22)
    s = p.sec("Dm Ebmaj7 Dm . Bb A Dm . .", dyn=(.66, .5)); s.tune("d4:3 c#:1 | d:2 g | f:3 e:1 | d:4 | f:2 d:1 bb3 | c#4:4 | d:4 | r:4 | r:4", "horn_m:0:.5 vlc:0:.4").pad("synth:45:.42:2 vox_low:48:.3:2 organ_q:53:.2:2").bass("cb:0:.42", "1-------").toll(.4, 4).ost("piano:50:.22", "1......./........")
    return p


def sneak():
    p = Piece(76, 4, "C phrygian", 27, "Necropolis stealth: Among the Graves"); bone = lambda s, k=1: s.drum("log", "3.....2./..2...33", k).drum("claves", "....2.../.......2", k).drum("bass", "4......./4..3....", k)
    s = p.sec("Cm . Dbmaj7 . Cm . F#dim7 G", dyn=(.55, .64)); bone(s); s.bass("cb_p:0:.9 vlc_p:0:.5", "1.....1./1..5...."); s.pad("vln_t:76:.2:2 synth:48:.3"); s.line("r:4 | r:2.5 g5:.5 ab g | r:4 | r:2.5 ab5:.5 c6 ab5 | r:4 | r:2.5 g5:.5 f# g | eb:4 | d:4", "solo_p:0:.6").hit("bow", 2, .3)
    s = p.sec("Cm Dbmaj7 Cm Bbm Ab . G .", dyn=(.66, .72)); bone(s); s.bass("cb_p:0:.9 vlc_p:0:.6", "1..1..5."); s.tune("c4:1.5 db:.5 c:1 g3 | ab3:2 c4:1 f | eb:1.5 f:.5 eb:1 c | db:3 bb3:1 | c4:1 eb ab:1.5 g:.5 | eb:3 r:1 | d:1 f b:1.5 ab:.5 | g:4", "bsn:0:.7 clar:0:.35").pad("vla_t:62:.26:2").ost("xylo:74:.22", "......1./...2....")
    s = p.sec("Fm . Gb . Fm . G .", dyn=(.7, .62)); bone(s, .9); s.pad("vox_low:50:.4:2 vln_t:77:.2:2"); s.tune("r:1 c5 f:1.5 e:.5 | ab:2 g:1 f | r:1 db5 gb:1.5 f:.5 | bb:2 ab:1 gb | r:1 c5 f:1.5 ab:.5 | c6:2 b5:1 c6 | b5:4 | g:4", "solo:0:.58").bass("cb_p:0:.8", "1.......").toll(.3, 4)
    s = p.sec("Cm Cm/Bb Ab G Fm Fm/Eb D7 G", key="C harmonic", dyn=(.62, .86)); bone(s, 1.1); s.ost("vlc_p:48:.6 harp:55:.35", "1.2.3.2.").bass("cb_p:0:.9", "1...1.1."); s.tune("c5:1 b4:.5 c5 g:2 | f:1.5 eb:.5 d:2 | eb:1 d:.5 eb ab:2 | g:1.5 f:.5 d:2 | f:1 e:.5 f c6:2 | ab:1.5 g:.5 f:2 | f#:1 g:.5 a c6:1 a5 | b:4", "clar:0:.62 vla:-1:.4").pad("vla_t:60:.26:2").swell(.45)
    s = p.sec("Cm . Dbmaj7 . Cm .", dyn=(.55, .5)); bone(s, .8); s.pad("vlc:46:.34 vln_t:76:.18:2 synth:48:.3").bass("cb_p:0:.85", "1......."); s.line("r:4 | r:2 c4:1 b3 | c4:4 | r:2 db4:1 ab3 | g3:4 | r:4", "horn_m:0:.5").toll(.3, 4)
    return p


def win():
    p = Piece(92, 4, "C harmonic", 28, "Necropolis victory")
    s = p.sec("Cm Ab Fm G Ab Db,G Cm . .", dyn=(1, 1.08)); s.tune("g4:1 c5:1.5 b4:.5 c5:1 | eb:1.5 d:.5 eb:1 ab | g:1 f ab:1.5 c6:.5 | b5:3 g:1 | c6:1.5 b5:.5 c6:1 eb | db:1 ab5 b:2 | c6:4 | r:4 | r:4", "tpts:0:.9 vln:0:.85 organ:0:.6 horns:-1:.85").under("tbn:0:.6").pad("organ:55:.5:3 vox:65:.5:3 tbns:51:.5:3").bass("organ:0:.6 cb:0:.9 tuba:0:.7", "1---5---/1---5---/1---5---/1---5---/1---5---/1---5---/1-------/......../........").drum("timp", "8..58.5./8..58.5./8..58.5./8..58.5./8..58.5./88888888/9......./......../........").drum("bass", "9...6.../9...6.../9...6.../9...6.../9...6.../9...6.../9......./......../........"); s.toll(.7, 2).hit("crash", 0, .9).hit("gong", 0, .5).hit("crash", 6, 1).hit("gong", 6, .7)
    s.last("organ:60:.5:3 horns:60:.8:3 tbns:51:.8:3 vln:75:.8:2 cb:36:.85 timp_r:36:.7", 6, 6)
    return p


def lose():
    p = Piece(58, 4, "C harmonic", 29, "Necropolis defeat")
    s = p.sec("Cm Cm/Eb Dm7b5 Ab G Cm", dyn=(.9, .55)); s.tune("c5:3 b4:1 | c5:2 eb | d:3 c:1 | ab4:4 | g:1.5 ab:.5 b:2 | c5:4", "vlc:0:.7 organ_q:0:.5").pad("vla:58:.4:2 vox_low:48:.4:2").bass("cb:0:.7", "1-------").toll(.6, 2).drum("bass", "5......."); s.last("organ_q:55:.4:3 cb:36:.6 vlc:48:.5", 6)
    return p


L = {"loop": False, "tune": 1}
PIECES = {"N-T10": (town, "Necropolis: The Bell Below", 3.4), "N-T11": (battle, "Necropolis battle: Dance of Bones", 2.3), "N-T12": (siege, "Necropolis siege: The Dead Do Not Tire", 2.8), "N-T13": (march, "Necropolis march: The Long Column", 2.8), "N-T14": (day, "Dead land by day: Ash and Wind", 4.0),
          "N-T15": (night, "Dead land by night: What Sleeps Beneath", 4.4), "N-T16": (sneak, "Necropolis stealth: Among the Graves", 3.2), "N-T17": (win, "Necropolis victory", 3.4, L), "N-T18": (lose, "Necropolis defeat", 3.8, L)}
