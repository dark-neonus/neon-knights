"""Music of the elves: flute, oboe, harp, solo violin, light drums, glass and bells; a land full of magic. Theme "Silver Boughs": a swinging climb through the dorian mode that stops on its bright sixth."""
from compose import Piece

A = "b4:1 e5:.5 f#:1 g:.5 | a:1.5 f#:1 d:.5 | g:1 a:.5 b:1 d6:.5 | c#:3 | c6:1 b5:.5 a:1 g:.5 | b:1.5 g:1 d:.5 | e:1 f#:.5 g:1 b4:.5 | e5:2.5 r:.5"
Ac = "Em D G A Cmaj7 G/B Cmaj7 Em"
B = "d5:1 g:.5 b:1 a:.5 | g:1.5 c#6:1.5 | b5:1 a:.5 g:1 e:.5 | f#:3 | e:1 g:.5 c6:1 b5:.5 | a:1.5 d6:1 c:.5 | b5:1 g:.5 a:1 f#:.5 | b:3"
Bc = "G A/G Em D Cmaj7 D7 Em,D Bm"
W = "b4:.5 e5:1 f#:.5 g:1 f#:.5 e | a:1 f#:.5 d a4:1 d5 | g:.5 a:1 b:.5 d6:1.5 b5:.5 | c#6:1.5 b5:.5 a:2 | c6:.5 b5:1 a:.5 g:1 e | b:1.5 g:.5 d:1 g | e:.5 f#:1 g:.5 a:1 f#:.5 d# | e:3 r:1"
Wc = "Em D G A C G/B Am,B Em"
X = "e5:1.5 g:.5 b:2 | a:1 g:.5 f# d:2 | c:1 e g:1.5 f#:.5 | f#:3 d#:1 | e:1.5 g:.5 c6:2 | b5:1 a:.5 g d:2 | c:1 e a:1.5 g:.5 | f#:2 b"
Xc = "Em D C B C G Am B"
T4 = "b4:1 e5:1.5 f#:.5 g:1 | a:1.5 g:.5 f#:1 d | g:1 a:.5 b:1.5 d6:1 | c#:3 a5:1 | c6:1.5 b5:.5 a:1 g | b:2 g:1 d | e:1 f# g:1.5 f#:.5 | e:4" # the theme in four
T4c = "Em D G A Cmaj7 G/B C,D Em"


def town():
    p = Piece(88, 3, "E dorian", 11, "Elven town: Silver Boughs"); p.six = True; h = lambda s, v=.5: s.arp("harp:62:%.2f" % v, 6, "wave", 2)
    s = p.sec("Em . A/E . Em . A/E .", dyn=(.5, .62)); h(s); s.pad("vln_t:78:.2:2 vla:64:.3:2").ost("glock:88:.22", "1..3../..2..."); s.line("r:3 | r:3 | r:1.5 e5:1 f#:.5 | a:2 r:1 | r:3 | r:1.5 b5:1 c#6:.5 | e:3 | r:3", "flute_e:0:.45"); s.hit("chimes", 0, .4)
    s = p.sec(Ac, dyn=(.62, .7)); h(s); s.tune(A, "flute:0:.7").pad("vla:62:.34:2").bass("cb_p:0:.6", "1.....")
    s = p.sec(Ac, dyn=(.7, .8)); h(s, .45); s.tune(A, "oboe:0:.68").counter("solo:76:.42", 1.5).pad("vla:60:.38:2 vlc:50:.42").bass("cb_p:0:.7 vlc_p:0:.5", "1..5..").drum("hand", "3..2.2", .9).drum("triangle", "3.....", .6)
    s = p.sec(Bc, key="G lydian", dyn=(.78, .9)); h(s); s.tune(B, "solo:0:.8").under("clar:0:.45").pad("vln:74:.32:2 vla:62:.4:2 vlc:50:.45").bass("cb:0:.6", "1-----").drum("hand", "4..2.2").ost("glock:88:.2", "..3..."); s.swell(.45).run("flute:0:.45 harp:0:.5", "b5", 1.5, 6)
    s = p.sec(Ac, dyn=(.92, 1)); s.arp("harp:62:.5", 12, "wide"); s.tune(A, "vln:0:.8 flute:0:.5").counter("horns:58:.58", 1.5).pad("vla:62:.45:2 vlc:50:.5 vox:69:.25:2").bass("cb:0:.75 vlc:0:.4", "1--5--").drum("hand", "5.35.3").drum("tamb_s", "..2..2", .7); s.hit("ride", 0, .4)
    # deeper into the wood: another light
    s = p.sec("Cmaj7 . Abmaj7 . Fmaj7 . Bsus4 B", key="C lydian", dyn=(.68, .6)); s.arp("harp:60:.42", 6, "up", 3); s.pad("vln_t:78:.24:2 vox:69:.25:3 vlc:48:.35"); s.tune("b5:2 g:1 | e:3 | c6:2 g5:1 | eb:3 | a5:2 e:1 | c:1.5 e | f#:3 | d#:3", "clar:0:.62", at=0).ost("glock:90:.24", "3..2../1....."); s.hit("belltree", 2, .4).hit("bow", 4, .25)
    s = p.sec("Em G/D Cmaj7 A/C# Em/B Am7 D B", dyn=(.62, .95)); h(s, .45); s.tune("e5:1 b:.5 a:1 g:.5 | b:1.5 d6:1.5 | b5:1 g:.5 e:1 g:.5 | a:2 e:1 | g:1 e:.5 b:1 a:.5 | c6:1.5 a5:1 g:.5 | f#:1 a:.5 d6:1 c:.5 | b5:1.5 d#:1.5", "solo:0:.78").counter("vlc:54:.55", 1.5).pad("vla:62:.42:2").bass("cb:0:.65", "1-----").drum("hand", "3..2.2/4.24.2"); s.swell(.6).roll(1, .5).run("vln:0:.4 flute:0:.5", "g5", 1.5, 6)
    s = p.sec(Bc, key="G lydian", dyn=(1, 1.05)); s.arp("harp:62:.55", 12, "wide"); s.tune(B, "vln:0:.85 flute:0:.6").under("oboe:0:.45 vla:0:.5").counter("horns:58:.62", 1.5).pad("vox:69:.35:3 vlc:52:.5").bass("cb:0:.8", "1--5--").drum("hand", "5.35.3").drum("timp", "6..4..").ost("glock:88:.26", "3..1.."); s.hit("ride", 0, .5).hit("belltree", 0, .5)
    s = p.sec("Em D G A Cmaj7 G/B Cmaj7 A", dyn=(.9, .6)); h(s); s.tune(A, "flute:0:.7 clar:-1:.4").pad("vln:74:.3:2 vla:62:.36:2 vlc:50:.4").bass("cb_p:0:.7", "1..5..").drum("hand", "3..2.2", .7)
    return p


def battle():
    p = Piece(150, 4, "E minor", 12, "Elven battle: Storm of Leaves"); wood = lambda s, k=1: s.drum("hand", "7.35.375/7.35.533", k).drum("tenor_h", "6..5..4./6..5..44", .9 * k).drum("log", "3.3.33.3", .8 * k); h = lambda s, v=.5: s.arp("harp:64:%.2f" % v, 8, "wide", .8)
    s = p.sec("Em . . . C . Am B", dyn=(.55, .95)); s.ost("vla_s:62:.75 harp:62:.5", "1.21.213/1.31.312").drum("hand", "5..3..4.", .9).drum("log", "3..3..3./3..3.33."); s.line("r:4 | r:2 b4:.5 e5:1.5 | f#:4 | r:2 f#5:.5 a:1.5 | g:4 | r:1 g5:.5 b:1 e6:1.5 | c6:4 | b5:2 d#6", "flute:0:.62 picc:1:.3").bass("cb_p:0:.8 vlc_p:0:.7", "1..1..5.").swell(.6).fill("tenor_h", 2, .8).run("vln:0:.55 clar:0:.4", "e5", 2)
    s = p.sec(Wc, dyn=(.9, .94)); wood(s, .9); h(s); s.tune(W, "solo:0:.95 flute:0:.45").ost("vla_s:62:.65 vlc_s:50:.7", "1.21.213/1.31.312").bass("cb_s:0:.85", "1..1..5.").hit("ride", 0, .5)
    s = p.sec(Wc, dyn=(.96, 1.02)); wood(s); h(s); s.tune(W, "vln:0:.95 oboe:0:.5 picc:1:.35").counter("horns:60:.68").ost("vla_s:62:.6 vlc_s:50:.7", "12312312/13213213").bass("cb_s:0:.9 vlc_s:0:.5", "1..1..5.").drum("bass", "7.....5.").stab("horn_s:60:.5:3", "......7./..7..7.."); s.hit("crash", 0, .55).run("flute:0:.5 clar:0:.45", "e5", 2, 6)
    s = p.sec(Xc, dyn=(1, .92)); wood(s, .85); h(s, .45); s.tune(X, "horns:0:.9 vla:0:.55").counter("vln:78:.7 flute:78:.45").bass("cb:0:.8 vlc:0:.6", "1---5---/1---5-w-").pad("vox:67:.3:3 tbn:50:.4:2").ost("vla_s:62:.45", "1.231.23").drum("timp", "7...5..."); s.hit("crash", 0, .6)
    # arrows from the dark: plucked strings, rushing woodwind
    s = p.sec("Em . F . Em . F#m7b5 B", dyn=(.65, .85)); s.ost("vln_p:74:.6 vla_p:62:.6 harp:62:.45", "1..2..3./2..3..1.").bass("cb_p:0:.9 vlc_p:0:.6", "1..1..1.").drum("log", "4..4..4./4..4.444").drum("hand", "......4./....3.33"); s.tune("r:1 b5:.5 a g f# e:1 | r:4 | r:1 c6:.5 b5 a g f:1 | r:4 | r:1 b5:.5 c6 d c b5:1 | r:4 | r:1 e6:.5 d c b5 a:1 | b:2 d#", "flute:0:.75 picc:1:.35", at=0); s.line("r:4 | r:1 g5:.5 f# e d b4:1 | r:4 | r:1 a5:.5 g f e c:1 | r:4 | r:1 g5:.5 a b a g:1 | r:4 | f#5:2 a", "clar:0:.6 oboe:0:.5").pad("vln_t:76:.32:2").swell(.6)
    s = p.sec("Am . Em . F . B .", dyn=(.88, 1)); wood(s); s.tune("a4:.5 c5:1 d:.5 e:1.5 c:.5 | e:1 d:.5 c a4:2 | b4:.5 e5:1 f#:.5 g:1.5 e:.5 | g:1 f#:.5 e b4:2 | c5:.5 f:1 g:.5 a:1.5 f:.5 | a:1 g:.5 f c:2 | d#:.5 f#:1 a:.5 b:2 | c6:1 b5 a f#", "vlc:0:.8 horns:0:.75").ost("vln_s:76:.65 vla_s:62:.55", "..121.23/..123.21").bass("cb_s:0:.9", "1..1..1.").stab("tbn_s:52:.5:3", "7......./......7.").hit("crash", 0, .55); s.fill("tenor", 4, .8).swell(.75).run("vln:0:.6 flute:0:.5", "g5", 2)
    # Silver Boughs above the storm
    s = p.sec(T4c, dyn=(1, 1.03)); wood(s, .9); h(s, .5); s.tune(T4, "vln:0:.95 tpt:0:.55 flute:0:.5").under("horns:0:.6").counter("vlc:53:.65").pad("vla:62:.42:2 vox:67:.3:2").bass("cb:0:.8 tuba:0:.35", "1---5-w-").drum("timp", "7..5..5.").ost("vla_s:62:.45", "12321232"); s.hit("crash", 0, .65).hit("belltree", 0, .5)
    s = p.sec("Cmaj7 . Abmaj7 . Fmaj7 . B .", key="C lydian", dyn=(.6, .5)); s.arp("harp:62:.5", 8, "wide", 2.5); s.pad("vln_t:78:.28:2 vox:69:.32:3 vlc:48:.4"); s.tune("r:2 g5:1 b | e6:3 d:1 | c:2 g5 | r:4 | r:2 e5:1 a | c6:3 b5:1 | a:2 f# | d#:4", "solo:0:.7").drum("hand", "4......./3...2...", .8).hit("belltree", 0, .5).ost("glock:88:.26", "3..2..1./...2...."); s.hit("bow", 4, .35)
    s = p.sec("Em Em/G Am Am/C C D B .", dyn=(.55, 1.08)); s.ost("vla_s:62:.75 vlc_s:50:.75", "1.11.111/1.11.112").drum("hand", "5.35.355").drum("log", "3.33.333").drum("tenor", "5...5.../5..5..5./6.6.6.6./66666666"); s.line("b4:4 | e5:4 | e5:4 | a5:4 | g5:4 | a5:4 | b5:4 | d#6:4", "vln:0:.6 horns:-1:.5 vla:-1:.4").bass("cb_s:0:.9", "1.1.1.1."); s.swell(.9).roll(2, .8).run("vln:0:.7 flute:0:.6 clar:0:.5 picc:1:.35", "c#6", 2, 6)
    s = p.sec(Wc, up=2, dyn=(1.05, 1.05)); wood(s, 1.05); h(s, .5); s.tune(W, "vln:0:1 tpts:0:.7 picc:1:.4").under("oboe:0:.5 clar:0:.45").counter("horns:60:.8").ost("vla_s:62:.6 vlc_s:50:.75", "12312312/13213213").bass("cb_s:0:.95 tuba_s:0:.5", "1..1..5.").drum("bass", "8..5..6.").stab("tbn_s:53:.6:3", "8..8..7."); s.hit("crash", 0, .9).hit("crash", 4, .6)
    s = p.sec(Xc, up=2, dyn=(1.08, 1.1)); wood(s, 1.05); h(s, .5); s.tune(X, "horns:0:.95 tpts:0:.75 vla:0:.6").counter("vln:79:.9 flute:79:.55").pad("vox:67:.45:3 tbns:53:.5:3").bass("cb:0:.9 vlc:0:.7 tuba:0:.5", "1---5---/1---5-w-").ost("vla_s:62:.5", "1.231.23").drum("timp", "8..5..6.").drum("bass", "8...6..."); s.hit("crash", 0, .9).hit("crash", 4, .7).fill("tenor_h", 4, .9)
    s = p.sec("C G/B Am G F C/E D B", key="E minor", dyn=(1.08, .98)); wood(s); h(s, .5); s.tune("g5:1 c6:1.5 b5:.5 a:1 | b:1.5 a:.5 g:2 | c6:1 b5:.5 a e:1.5 a:.5 | g:3 d:1 | c:1 f:1.5 g:.5 a:1 | g:1.5 e:.5 c:1 g | a:1 d6:1.5 c:.5 a5:1 | b:2 f#", "vln:0:1 tpts:0:.7 flute:1:.4").under("horns:0:.75").counter("vlc:53:.7").pad("vox:68:.45:3 vla:62:.45:2").bass("cb:0:.9 tuba:0:.5", "1---5-w-").drum("timp", "8..5..6.").drum("bass", "7...5..."); s.hit("crash", 0, .9).hit("belltree", 0, .6).hit("crash", 4, .6)
    s = p.sec("Em . D . C . B .", dyn=(.9, .58)); wood(s, .75); s.ost("vla_s:62:.7 harp:62:.45", "1.21.213/1.31.312").bass("cb_s:0:.8 vlc_p:0:.6", "1..1..5."); s.tune("r:2 e5:.5 b:1.5 | g:1 f#:.5 e b4:2 | r:2 d5:.5 a:1.5 | f#:1 e:.5 d a4:2 | r:2 c5:.5 g:1.5 | e:1 d:.5 c g4:2 | r:2 b4:.5 f#5:1.5 | d#:4", "solo:0:.8 flute:0:.35")
    return p


def siege():
    p = Piece(118, 4, "B minor", 13, "Elven siege: Roots Break Stone"); root = lambda s, k=1: s.drum("giant", "8..5..7./8..5.5.6", k).drum("hand", "..4.4..4/..4.4.44", k).drum("bass", "8.......", k)
    s = p.sec("Bm . G . Em . F# .", dyn=(.6, .9)); root(s, .8); s.bass("vlc_s:0:.9 cb_s:0:.95", "1..1..1./1..1.11.").pad("vla_t:60:.35:2"); s.line("f#4:4 | b4:3 c#5:1 | d:4 | b4:3 d5:1 | e:3 d:1 | b4:4 | c#5:4 | a#4:4", "horns:0:.68").ost("harp:60:.4", "1..2..3."); s.swell(.6)
    s = p.sec("Bm A D E G D/F# G,A Bm", key="B dorian", dyn=(.92, .98)); root(s); s.tune("f#4:1 b:1.5 c#5:.5 d:1 | e:1.5 d:.5 c#:1 a4 | d5:1 e:.5 f#:1.5 a:1 | g#:3 e:1 | g:1.5 f#:.5 e:1 d | f#:2 d:1 a4 | b:1 c#5 d:1.5 c#:.5 | b4:4", "horns:0:.9 vlc:0:.7").ost("vla_s:62:.65 harp:62:.4", "1.21.213/1.31.312").bass("cb_s:0:.95 vlc_s:0:.5", "1..1..1.").pad("tbn:48:.4:2").hit("crash", 0, .55)
    s = p.sec("G A Bm F#m G D Em F#", dyn=(.96, 1.02)); root(s); s.tune("d5:1.5 g:.5 b:2 | a:1 g:.5 f# e:2 | f#:1 b:1.5 c#6:.5 d:1 | c#:3 a5:1 | b:1.5 a:.5 g:1 d | f#:1.5 e:.5 d:2 | e:1 g b:1.5 g:.5 | a#:2 c#6", "vln:0:.95 flute:0:.5").under("oboe:0:.5 vla:0:.5").counter("horns:57:.68").bass("cb:0:.85 vlc:0:.6 tuba:0:.4", "1---5---/1---5-w-").arp("harp:62:.45", 8, "wide").pad("vox:66:.3:3").drum("timp", "7..5..5."); s.hit("crash", 0, .65)
    # the trees walk
    s = p.sec("Bm . C . Bm . C F#", dyn=(.85, 1)); s.drum("giant", "9...8.../9...8.7.").drum("bass", "9...7...").drum("log", "..4..4.4").tune("b3:1.5 d4:.5 f#:2 | e:1 d:.5 c# b3:2 | c4:1.5 e:.5 g:2 | f#:1 e:.5 d c:2 | d4:1.5 f#:.5 b:2 | a:1 g:.5 f# d:2 | e:1 g c5:1.5 b4:.5 | a#4:4", "tbns:0:.9 bsn:0:.6 tuba:-1:.6"); s.line("r:4 | r:2.5 f#5:.5 b c#6 | d:1 r:3 | r:2.5 g5:.5 c6 d | e:1 r:3 | r:2.5 f#5:.5 b d6 | c:4 | a#5:4", "vln:0:.7 flute:0:.5 picc:1:.3").bass("cb_s:0:.95 vlc_s:0:.8", "1...1..."); s.pad("vln_t:76:.3:2").swell(.7)
    s = p.sec("Em Bm/D C G Am Em/G F#m7b5 F#", key="E minor", dyn=(.95, .8)); root(s, .85); s.tune("b4:1 e5 g:1.5 f#:.5 | f#:2 d:1 b4 | e5:1 g c6:1.5 b5:.5 | b:3 g:1 | a:1.5 b:.5 c6:1 a5 | b:1.5 a:.5 g:1 e | c:1 e a:1.5 g:.5 | f#:2 a#", "solo:0:.95 oboe:0:.4").counter("vlc:53:.65").pad("vla:62:.45:2 horn:55:.4").arp("harp:62:.45", 8, "wide").bass("cb:0:.8", "1---5---"); s.hit("ride", 0, .5)
    s = p.sec("Gmaj7 . Ebmaj7 . Cmaj7 . F# .", key="G lydian", dyn=(.55, .55)); s.pad("vln_t:78:.28:2 vox:68:.32:3 vlc:46:.4").arp("harp:62:.45", 8, "wide", 2.5).drum("giant", "5......./4..3....", .9); s.tune("r:2 d5:1 f# | b:3 a:1 | g:2 d | r:4 | r:2 e5:1 g | b:3 a:1 | a#:2 f# | c#:4", "flute_e:0:.7").ost("glock:88:.24", "3..2..1./...2....").hit("belltree", 0, .5).hit("bow", 2, .35)
    s = p.sec("Bm Bm/D Em Em/G G A F# .", dyn=(.6, 1.08)); root(s, .85); s.ost("vlc_s:50:.85 vla_s:62:.7", "1.11.111/1.11.112").bass("cb_s:0:.9", "1.1.1.1."); s.line("f#4:4 | b4:4 | b4:4 | e5:4 | d5:4 | e5:4 | f#5:4 | a#5:4", "vln:0:.65 horns:0:.55").drum("tenor", "4...4.../4..4..4./5.5.5.5./66666666").stab("tpt_s:66:.5:3", "......../......../......7./..7..7.7"); s.swell(.9).roll(2, .85).fill("tenor", 4, .9, 6).run("vln:0:.65 flute:0:.5 clar:0:.45", "a5", 2, 6)
    s = p.sec("Bm A D E G D/F# G,A Bm", key="B dorian", up=1, dyn=(1.06, 1.08)); root(s, 1.1); s.tune("f#4:1 b:1.5 c#5:.5 d:1 | e:1.5 d:.5 c#:1 a4 | d5:1 e:.5 f#:1.5 a:1 | g#:3 e:1 | g:1.5 f#:.5 e:1 d | f#:2 d:1 a4 | b:1 c#5 d:1.5 c#:.5 | b4:4", "tpts:0:.95 horns:0:.9 vln:1:.8").ost("vla_s:62:.65 vlc_s:50:.8", "12312312/13213213").bass("cb_s:0:.95 tuba:0:.6", "1..1..1.").pad("vox:67:.45:3 tbns:51:.5:3").drum("timp", "8..5..6.").arp("harp:62:.45", 8, "wide"); s.hit("crash", 0, 1).hit("crash", 4, .7).hit("gong", 0, .3)
    s = p.sec("G A Bm F#m G D Em F#", up=1, dyn=(1.08, .7)); root(s); s.tune("d5:1.5 g:.5 b:2 | a:1 g:.5 f# e:2 | f#:1 b:1.5 c#6:.5 d:1 | c#:3 a5:1 | b:1.5 a:.5 g:1 d | f#:1.5 e:.5 d:2 | e:1 g b:1.5 g:.5 | a#:2 f#", "vln:0:1 flute:0:.55 tpt:0:.6").under("horns:0:.75").counter("vlc:53:.75").pad("vox:67:.42:3 vla:62:.45:2").bass("cb:0:.9 tuba:0:.5", "1---5-w-").arp("harp:62:.45", 8, "wide").drum("timp", "8..5..5."); s.hit("crash", 0, .85).hit("belltree", 0, .5)
    return p


def march():
    p = Piece(112, 4, "D dorian", 14, "Elven march: The Green Road"); step = lambda s, k=1: s.drum("hand", "6..45.3./6..45.33", k).drum("tamb_s", "..3...3.", .8 * k).drum("tenor_h", "4...3...", k)
    T = "a4:.5 d5:1 e:.5 f:1 e:.5 d | g:1.5 f:.5 e:1 c | f:.5 g:1 a:.5 c6:1 a5 | b:3 g:1 | bb:1 a:.5 g a:1 f | a:1.5 f:.5 c:1 f | d:1 e:.5 f g:1 e | d:3 r:1"; Tc = "Dm C F G Bb F/A Gm,C Dm"
    s = p.sec("Dm . G/D .", dyn=(.55, .7)); step(s, .8); s.bass("cb_p:0:.8 vlc_p:0:.6", "1..5..1."); s.arp("harp:60:.45", 8, "up", .8)
    s = p.sec(Tc, dyn=(.72, .78)); step(s, .9); s.tune(T, "picc:1:.4 flute:0:.72").bass("cb_p:0:.8 bsn_s:0:.6", "1..5..1.").arp("harp:60:.42", 8, "up", .8)
    s = p.sec(Tc, dyn=(.82, .9)); step(s); s.tune(T, "solo:0:.85 clar:0:.45").under("oboe:0:.5").counter("horn:57:.52").bass("cb_s:0:.8 vlc_p:0:.7", "1..5..1.").ost("vla_s:62:.45", "..2..3.2"); s.hit("triangle", 0, .5)
    s = p.sec("Bb C Dm . Bb F Gm A", key="D minor", dyn=(.88, .95)); step(s); s.tune("d5:1.5 f:.5 bb:2 | a:1 g:.5 f e:1 g | f:1.5 e:.5 d:1 a | a:3 r:1 | bb:1.5 a:.5 g:1 f | a:1.5 g:.5 f:1 c | d:1 g bb:1.5 g:.5 | a:2 c#6", "horns:0:.85 vlc:0:.55").counter("flute:77:.55 vln:77:.45").pad("vla:62:.42:2").bass("cb:0:.75", "1---5-w-").arp("harp:62:.42", 8).drum("timp", "6...4..."); s.swell(.5).run("vln:0:.5 clar:0:.4", "f5", 1.5)
    s = p.sec(Tc, up=2, dyn=(.95, 1.02)); step(s, 1.1); s.tune(T, "vln:0:.9 flute:0:.5 tpt:0:.4").under("clar:0:.45 vla:0:.5").counter("horns:59:.65").bass("cb_s:0:.85 tuba_s:0:.4", "1..5..1w").ost("vla_s:62:.45", "12312312").drum("timp", "7..5..5.").arp("harp:62:.42", 8); s.hit("crash", 0, .5)
    s = p.sec("Gmaj7 . Em . C . Asus4 A", key="G major", dyn=(.62, .72)); s.arp("harp:62:.48", 8, "wave", 2); s.drum("hand", "4..32.../3...2.2."); s.tune("r:1 d5 g:1.5 a:.5 | b:3 a:1 | g:1.5 f#:.5 e:1 b4 | e5:4 | r:1 e5 g:1.5 a:.5 | c6:2 b5:1 g | a:2 d | c#:4", "oboe:0:.72").pad("vln_t:76:.26:2 vla:62:.36:2 vlc:48:.4").ost("glock:88:.2", "3......./..2.....").bass("cb_p:0:.7", "1...5...").swell(.55).run("flute:0:.5 vln:0:.45", "f5", 1.5)
    s = p.sec(Tc, dyn=(1, 1.05)); step(s, 1.15); s.tune(T, "tpts:0:.75 vln:0:.95 picc:1:.35").under("horns:0:.65").counter("vlc:53:.65 bsn:53:.45").bass("cb_s:0:.9 tuba:0:.45", "1..5..1.").pad("vox:67:.3:3 vla:62:.42:2").drum("timp", "8..5..5.").drum("bass", "7..5....").arp("harp:62:.45", 8); s.hit("crash", 0, .7).hit("crash", 4, .4)
    s = p.sec("Dm C G/B Bb Dm/A G Asus4 A", dyn=(.8, .55)); step(s, .8); s.tune("a5:1.5 g:.5 f:1 d | e:1.5 d:.5 c:2 | d:1 g b:1.5 a:.5 | bb:3 f:1 | f:1.5 e:.5 d:2 | b4:1 d5 g:2 | e:4 | c#:4", "clar:0:.65 flute:0:.4").bass("cb_p:0:.75 vlc_p:0:.6", "1..5..1.").arp("harp:60:.42", 8).pad("vla:60:.34:2")
    return p


def day():
    p = Piece(60, 4, "D major", 15, "Forest by day: Light through Leaves"); h = lambda s, v=.42: s.arp("harp:62:%.2f" % v, 8, "wide", 3.5)
    s = p.sec("Dadd9 . Emadd9 .", key="D lydian", dyn=(.55, .62)); h(s); s.pad("vln_t:81:.18:2 vla:66:.28:2").hit("chimes", 0, .35); s.line("r:4 | r:4 | r:2.5 e6:.25 f# e:1 | r:4", "flute_s:0:.35 picc:0:.2")
    s = p.sec("D E/D D E/D Bm G", key="D lydian", dyn=(.62, .7)); h(s); s.pad("vla:64:.32:2 vlc:50:.36").tune("r:1 a5:1.5 f#:.5 e:1 | g#:3 r:1 | r:1 f#5:1.5 e:.5 d:1 | b4:3 r:1 | d5:1 f# b:1.5 a:.5 | g:4", "flute_e:0:.6").ost("glock:88:.18", "......3./...1....")
    s = p.sec("Em7 . F#m . Gmaj7 . A .", dyn=(.68, .75)); h(s, .38); s.pad("vln:76:.26:2 vla:64:.34:2 vlc:50:.4").bass("cb:0:.42", "1-------").tune("r:4 | b4:1 e5 g:1.5 f#:.5 | f#:3 c#:1 | r:4 | r:1 d5 f#:1 b | a:3 g:1 | e:2 c# | r:4", "clar:0:.58"); s.line("r:1 g5:.5 b d6:2 | r:4 | r:4 | r:1 a5:.5 c#6 e:2 | r:4 | r:4 | r:4 | r:1 e5:.5 a c#6:2", "oboe:0:.36")
    s = p.sec("Bbmaj7 . Fmaj7 . Gmaj7 . Dadd9 .", key="F lydian", dyn=(.66, .74)); s.arp("harp:60:.4", 6, "up", 4); s.pad("vox:68:.26:3 vln_t:80:.18:2 vlc:46:.36").tune("r:2 f5:1 a | d6:3 c:1 | a5:2 e | r:4 | r:2 d5:1 f# | b:3 a:1 | f#:4 | r:4", "solo:0:.55").hit("belltree", 0, .35).hit("belltree", 4, .3).ost("glock:88:.2", "3......./....2...")
    s = p.sec("G A/G F#m Bm Em7 A7 D .", dyn=(.74, .78)); h(s, .42); s.tune("b4:1 d5 g:1.5 f#:.5 | e:3 c#:1 | f#:1.5 g:.5 a:1 c#6 | b5:3 r:1 | g:1.5 f#:.5 e:1 b4 | c#5:2 e | f#:4 | r:4", "vln:0:.55 flute:0:.4").counter("horn:57:.36", 2).pad("vla:62:.36:2 vlc:50:.42").bass("cb:0:.48", "1-------")
    s = p.sec("D E/D . Gm6/D D . Emadd9 A", key="D lydian", dyn=(.66, .55)); h(s, .38); s.pad("vla:64:.3:2 vln_t:81:.16:2"); s.tune("r:4 | r:1 e5 g#:1.5 b:.5 | b:4 | bb:2 g | f#:4 | r:4 | e5:1 g b:2 | a:4", "oboe:0:.45"); s.line("r:4 | r:4 | r:2 e6:.25 d e:1.5 | r:4 | r:2.5 a5:.5 d6:1 | r:4 | r:4 | r:4", "flute_s:0:.3").hit("chimes", 4, .3)
    return p


def night():
    p = Piece(54, 4, "B minor", 16, "Forest by night: Fireflies"); 
    s = p.sec("Bmadd9 . Gmaj7 .", dyn=(.6, .6)); s.pad("vlc:47:.38:2 vln_t:78:.18:2 synth:59:.3:2").ost("glock:88:.2", "3...2.../..1....."); s.hit("belltree", 0, .3)
    s = p.sec("Bm Gmaj7 D/F# Emadd9 F#sus4 F#", dyn=(.62, .7)); s.arp("harp:57:.36", 6, "up", 4); s.pad("vla:62:.3:2 vlc:47:.38 synth:59:.3:2").tune("f#5:2 b:1.5 a:.5 | f#:3 d:1 | a:2 f#:1 d | e:4 | r:1 f#5 c#6:1.5 b5:.5 | a#:4", "flute_e:0:.52")
    s = p.sec("Gmaj7 . Emadd9 . Cmaj7 . F# .", dyn=(.68, .7)); s.arp("harp:57:.34", 6, "wide", 4); s.pad("vox:66:.26:3 vlc:46:.38 vla:60:.28 synth:55:.3:2").bass("cb:0:.42", "1-------").tune("r:4 | d5:1.5 e:.5 f#:1 b4 | g:3 f#:1 | r:4 | e5:1.5 f#:.5 g:1 b | b:3 g:1 | f#:4 | r:4", "clar:-1:.6").ost("glock:90:.18", "....3.../..2....."); s.hit("bow", 4, .25)
    s = p.sec("Dmaj7 . Bbmaj7 . Gm . A .", key="D major", dyn=(.66, .74)); s.arp("harp:60:.34", 6, "wide", 4); s.pad("vln:76:.24:2 vla:62:.32:2 vlc:46:.38").tune("r:2 f#5:1 a | c#6:3 b5:1 | a:2 f | r:4 | r:2 g5:1 bb | d6:3 c:1 | a5:4 | r:4", "solo:0:.55").bass("cb:0:.42", "1-------").hit("belltree", 0, .3); s.line("r:4 | r:4 | r:4 | r:1 d5:1 f a | r:4 | r:4 | r:4 | r:1 e5:1 a c#6", "flute:0:.32")
    s = p.sec("Bm A/C# D Em Gmaj7 F#7 Bmadd9 .", dyn=(.72, .62)); s.arp("harp:57:.34", 6, "up", 4); s.tune("b4:1 f#5:2 e:1 | e:1.5 c#:.5 a4:2 | d5:1 f# a:1.5 f#:.5 | g:3 e:1 | f#:1 d b4 g5 | e:2 c# | b4:4 | r:4", "horn_m:0:.6 vla:0:.3").counter("flute:77:.32", 2).pad("vln_t:78:.18:2 vlc:47:.38 synth:59:.25:2").bass("cb:0:.42", "1-------")
    s = p.sec("Gmaj7 . Bmadd9 . . .", dyn=(.6, .52)); s.pad("vox:66:.22:3 vlc:47:.34 synth:59:.3:2").ost("glock:88:.2", "3...2.../..1....."); s.line("r:4 | r:1 b5:1 f#:2 | r:4 | r:2 d6:1 c# | b5:4 | r:4", "flute_e:0:.4")
    return p


def sneak():
    p = Piece(92, 3, "A dorian", 17, "Elven stealth: Between the Trees"); p.six = True; leaf = lambda s, k=1: s.drum("log", "3..2.2/..3..2", k).drum("cabasa", "....1./2...../...1../......", k).drum("hand", "3.....", k)
    s = p.sec("Am . . . F . E .", key="A minor", dyn=(.55, .62)); leaf(s); s.ost("vlc_p:50:.6 harp:57:.35", "1..2.3/..1..2").bass("cb_p:0:.8", "1....."); s.pad("vln_t:76:.2:2"); s.line("r:3 | r:3 | r:1.5 e5:.5 d c | r:3 | r:3 | r:1.5 f5:.5 e c | b4:3 | r:3", "clar:0:.5")
    s = p.sec("Am . D . F . E .", dyn=(.62, .7)); leaf(s); s.ost("vla_p:62:.5 harp:57:.32", "1..3.2/..2..1").bass("cb_p:0:.85 vlc_p:0:.6", "1..5.."); s.tune("r:.5 a4 e5 d:1 c:.5 | e:1.5 c:.5 a4:1 | r:.5 a4 f#5 e:1 d:.5 | f#:1.5 d:.5 a4:1 | r:.5 c5 a g:1 f:.5 | a:1.5 f:.5 c:1 | b4:1 d5:.5 g#:1 f:.5 | e:3", "flute:0:.62").pad("vla_t:62:.24:2")
    s = p.sec("Bbmaj7 . Am . Bbmaj7 . E .", key="A phrygian", dyn=(.66, .6)); leaf(s, .8); s.arp("harp:60:.34", 6, "wide", 2); s.pad("vox:67:.22:3 vln_t:80:.18:2 vlc:46:.35"); s.tune("d5:2 f:1 | a:1.5 g:.5 f:1 | e:3 | r:3 | d5:2 f:1 | bb:1.5 a:.5 f:1 | g#:3 | e:3", "oboe:0:.56").ost("glock:88:.2", "...3../.....2").bass("cb_p:0:.7", "1.....").hit("bow", 0, .3)
    s = p.sec("Am Am/G F Dm/F Em Em/D C E", key="A minor", dyn=(.64, .85)); leaf(s, 1.1); s.ost("vla_s:62:.35 vlc_p:50:.55", "1.21.3/2.13.1").bass("cb_p:0:.9", "1..1.."); s.tune("e5:1 a:.5 g:1 e:.5 | g:1.5 e:1 c:.5 | f:1 a:.5 c6:1 a5:.5 | a:1.5 f:1.5 | g:1 b:.5 a:1 g:.5 | b:1.5 g:1 e:.5 | c:1 e:.5 g:1 c6:.5 | b5:1.5 g#", "solo_s:0:.7 clar:0:.45"); s.swell(.4)
    s = p.sec("Am . F . Dm . E .", key="A minor", dyn=(.8, .72)); leaf(s, 1.1); s.tune("a4:3 | c5:1.5 e | f:3 | e:1.5 c | d:3 | f:1.5 a | g#:3 | b4:3", "horn_m:0:.6 vlc:0:.4").ost("vln_p:76:.5 harp:60:.32", "..3..2/.1..2.").bass("cb_p:0:.9 vlc_p:0:.5", "1..1.5").pad("vla_t:62:.28:2")
    s = p.sec("Am . D . Am . D .", dyn=(.66, .7)); leaf(s); s.ost("harp:60:.36 marimba:62:.35", "1.32.1/3.21.2").bass("cb_p:0:.8", "1....."); s.tune("r:1.5 c6:.5 b5 a | e:3 | r:1.5 a5:.5 f# d | a4:3 | r:1.5 c5:.5 e a | c6:3 | b5:1 a:.5 f#:1 d:.5 | e:3", "flute:0:.55")
    s = p.sec("F . C/E . Dm . E .", key="A minor", dyn=(.7, .55)); leaf(s, .8); s.pad("vln_t:78:.22:2 vlc:46:.36 vox:66:.2:2").tune("c5:1.5 a4 | c5:3 | c5:1.5 g4 | e5:3 | f:1.5 d | a4:3 | g#4:3 | b4:3", "clar:0:.55").bass("cb_p:0:.75", "1..5..").arp("harp:57:.3", 6, "up", 2)
    return p


def win():
    p = Piece(116, 4, "E dorian", 18, "Elven victory")
    s = p.sec("Em D G A C D E . .", dyn=(1, 1.08)); s.tune("b4:1 e5:1.5 f#:.5 g:1 | a:1.5 g:.5 f#:1 d | g:1 a:.5 b:1.5 d6:1 | c#:3 a5:1 | c6:1.5 b5:.5 a:1 g | a:1 b c6 d | e:4 | r:4 | r:4", "vln:0:.95 tpts:0:.75 flute:0:.55").under("horns:0:.75").counter("vlc:53:.6").pad("vla:62:.5:2 vox:68:.45:3 tbn:52:.5:2").arp("harp:62:.5", 8, "wide", 2).bass("cb:0:.85 tuba:0:.45", "1---5-w-/1---5-w-/1---5-w-/1---5-w-/1---5-w-/1---5-w-/1-------/......../........").drum("hand", "6..45.3./6..45.33/6..45.3./6..45.33/6..45.3./66666666/8......./......../........").drum("timp", "8..5..5./8..5..5./8..5..5./8..5..5./8..5..5./8..5.5.5/9......./......../........"); s.hit("crash", 0, .7).hit("crash", 6, .85).hit("belltree", 6, .7).toll(.3, 6, 6)
    s.last("horns:64:.75:3 vln:80:.75:2 tpts:71:.6:2 cb:40:.8 vlc:52:.7 timp_r:40:.6", 6, 6)
    return p


def lose():
    p = Piece(62, 4, "E minor", 19, "Elven defeat")
    s = p.sec("Em D/E C B Am Em", dyn=(.9, .6)); s.tune("b4:1 e5:1.5 f#:.5 g:1 | a:1.5 g:.5 f#:1 d | g:1 e c:1.5 b4:.5 | d#:3 b4:1 | c5:1 e a4:2 | b4:4", "solo:0:.8").pad("vla:60:.4:2 vlc:50:.45 vox:66:.2:2").bass("cb:0:.65", "1-------").arp("harp:57:.4", 4, "up", 4); s.last("vlc:52:.45:2 flute:71:.35 cb:40:.6 harp:52:.4:3", 6)
    return p


L = {"loop": False, "tune": 1}
PIECES = {"E-T10": (town, "Elven town: Silver Boughs", 2.8), "E-T11": (battle, "Elven battle: Storm of Leaves", 2.1), "E-T12": (siege, "Elven siege: Roots Break Stone", 2.4), "E-T13": (march, "Elven march: The Green Road", 2.2), "E-T14": (day, "Forest by day: Light through Leaves", 3.4),
          "E-T15": (night, "Forest by night: Fireflies", 3.8), "E-T16": (sneak, "Elven stealth: Between the Trees", 2.8), "E-T17": (win, "Elven victory", 3.0, L), "E-T18": (lose, "Elven defeat", 3.4, L)}
