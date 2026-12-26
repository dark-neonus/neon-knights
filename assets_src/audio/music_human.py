"""Music of the men: noble brass, strings, snare. Theme "The White City": a rising fourth, a step beyond it, then home."""
from compose import Piece

A = "a4:1 d5:1.5 e:.5 f#:1 | g:1.5 f#:.5 e:1 d | f#:1.5 e:.5 d:1 a4 | e5:3 a4:1 | b4:1 f#5:1.5 e:.5 d:1 | b4:1 d5 g:1.5 f#:.5 | e:1 f#:.5 g a:1 c#5 | d5:3 r:1"
Ac = "D G/B D/A A Bm G Em7,A7 D"
B = "f#5:1 b:1.5 a:.5 g:1 | a:1.5 g:.5 f#:1 c# | d:1 g:1.5 f#:.5 e:1 | f#:2 d:1 a4 | g5:1 b:1.5 a:.5 g:1 | f#:1 e:.5 d b4:2 | b4:1 d5 c# e | a:3 a4:1"
Bc = "Bm F#m G D Em Bm G,A7 A"
# the same theme in the dress of war
W = "a4:.5 d5:1 d:.5 e f:1 e:.5 | g:1 f:.5 e f:1.5 d:.5 | d:.5 f:1 f:.5 g bb:1 a:.5 | a:1.5 g:.5 g:1 c6 | bb:.5 g:1 g:.5 a bb:1 a:.5 | a:1 f d:1.5 e:.5 | g:1 f:.5 e c#:1 e | a4:3 r:1"
Wc = "Dm Dm/C Bb F,C Gm Dm Em7b5,A7 A"
X = "d5:1.5 f:.5 bb:2 | a:1 g e c | c:1.5 e:.5 a:2 | g:1 f d a4 | bb4:1.5 d5:.5 g:2 | bb:1 a g e | a:3 f:1 | e:2 c#"
Xc = "Bb C Am Dm Gm C7 F A7"

LOW = "vlc:0:.8 cb:0:.8"; LOWS = "vlc_s:0:.9 cb_s:0:.95"
STR = "vln:72:.5:2 vla:60:.5:2 vlc:50:.5"


def town():
    p = Piece(92, 4, "D major", 1, "Human town: The White City")
    s = p.sec("D . G/D D", dyn=(.5, .62)); s.arp("harp:60:.55", 8, "wave").pad("vla:62:.35:2 vlc:50:.4"); s.line("r:4 | r:2 a4:1 d5 | b4:3 r:1 | a4:3 r:1", "horn:0:.42")
    s = p.sec(Ac, dyn=(.62, .7)); s.tune(A, "oboe:0:.72").arp("harp:60:.5", 8, "wave").pad("vla:60:.38:2 vlc:50:.42").bass("cb_p:0:.7", "1...5...")
    s = p.sec(Ac, dyn=(.7, .82)); s.tune(A, "flute:0:.7 vln:0:.6").counter("clar:62:.5").arp("harp:60:.45", 8, "wave").pad("vla:60:.42:2 vlc:50:.45").bass("cb:0:.6 vlc_p:0:.6", "1---5---").swell(.35)
    s = p.sec(Bc, dyn=(.78, .9)); s.tune(B, "solo:0:.8").under("oboe:0:.42").counter("vlc:52:.55").arp("harp:62:.5", 8, "up").pad("vln:70:.38:2 vla:60:.42:2").bass("cb:0:.7", "1-------"); s.roll(1, .4).swell(.6)
    s = p.sec(Ac, dyn=(.92, 1)); s.tune(A, "horns:0:.75 vlc:0:.55").counter("vln:74:.55 flute:74:.4").pad("vla:62:.5:2 tbn:50:.42:2").bass(LOW + " tuba:0:.4", "1---5-w-").arp("harp:62:.5", 8, "up").drum("timp", "7...5.4."); s.hit("crash", 0, .45)
    # to the relative keys: a thought of the wars behind the walls
    s = p.sec("Bm Em/B F#m Bm G D/F# Em F#7", dyn=(.8, .6)); s.tune("b4:1 e5:1.5 f#:.5 g:1 | g:1.5 f#:.5 e:2 | c#5:1 f#:1.5 g:.5 a:1 | f#:3 b4:1 | d5:1 g:1.5 a:.5 b:1 | a:1.5 g:.5 f#:2 | g:1 e b4 d5 | c#:3 r:1", "clar:0:.75").under("bsn:0:.5").pad("vln:72:.32:2 vla:60:.38:2 vlc:50:.42").bass("cb_p:0:.7", "1...5...").arp("harp:58:.4", 4)
    s = p.sec("Bm G D A/C# G D/F# Em A7", dyn=(.6, .95)); s.tune("r:2 f#4:1 b | d5:2 b4:1 d5 | f#:2 a4:1 d5 | e:3 c#:1 | b4:1 d5 g:1.5 f#:.5 | a:2 f#:1 d | e:1 g b:1.5 a:.5 | g:1 e c# a4", "vln:0:.7").counter("horn:57:.5").pad("vla:60:.45:2 vlc:50:.5 bsn:46:.4").bass("cb:0:.7", "1-------").arp("harp:60:.45", 8, "wide").roll(2, .6).swell(.75).run("flute:0:.45 vln:0:.4", "a5", 1)
    s = p.sec(Ac, dyn=(1, 1.06)); s.tune(A, "tpts:0:.8 vln:0:.85 horns:-1:.75").under("tpt:0:.5 vla:0:.5").counter("oboe:74:.5 clar:74:.4").pad("vlc:52:.55 tbns:54:.55:3").bass(LOW + " tuba:0:.55", "1---5-w-").drum("timp", "8...6.5.").drum("snare", "3...2.22/3...2233").arp("harp:62:.4", 8); s.hit("crash", 0, .7).hit("crash", 4, .45).toll(.3, 4)
    s = p.sec(Bc, dyn=(1, .72)); s.tune(B, "vln:0:.85 flute:0:.55").under("horns:0:.55").counter("vlc:54:.6").pad("vla:62:.5:2 tbn:52:.4:2").bass(LOW, "1---5---").arp("harp:62:.5", 8, "up").drum("timp", "6......./7...5...")
    s = p.sec("D G/B D/A A7 D . . .", dyn=(.66, .5)); s.tune("a4:1 d5:1.5 e:.5 f#:1 | g:1.5 f#:.5 e:1 d | f#:1.5 e:.5 d:2 | c#:3 e:1 | d:4 | r:4 | r:4 | r:4", "horn:0:.6").arp("harp:60:.5", 8, "wave").pad("vln:74:.3:2 vla:62:.35:2 vlc:50:.4").bass("cb:0:.5", "1-------"); s.line("r:4 | r:4 | r:4 | r:4 | r:2 a5:1 d6 | b5:3 r:1 | a5:4 | r:4", "flute:0:.42")
    return p


def battle():
    p = Piece(146, 4, "D minor", 2, "Battle: Banners Forward"); war = lambda s, k=1: s.drum("bass", "8...5.6./8..5..6.", k).drum("snare", "5.334.34/5.334.33/5.334.34/5.3353555", .9 * k).drum("timp", "8..58.5./8...5.5.", .85 * k)
    s = p.sec("Dm . . . Bb . Gm A", dyn=(.55, .95)); s.ost("vlc_s:50:.85 cb_s:38:.7", "1.111.12/1.111.21").drum("giant", "7..5..5./7..5.55.").stab("tbn_s:50:.6", "......../......8./......../7..7..8.").drum("snare", "......../......22/......../..2.2233"); s.line("r:4 | r:4 | r:2 a4:.5 d5:1.5 | e5:2 f:2 | d5:4 | r:2 d5:.5 f:1.5 | g:4 | e:2 c#", "horns:0:.62").fill("snare", 2, .8).swell(.7)
    s = p.sec(Wc, dyn=(.92, .95)); s.tune(W, "horns:0:.88 vla:0:.5").ost("vlc_s:48:.8 vla_s:60:.62", "1.121.13/1.121.23").bass("cb_s:0:.9 tuba_s:0:.5", "1..11.5.").pad("tbn:48:.4:2"); war(s, .85); s.hit("crash", 0, .7)
    s = p.sec(Wc, dyn=(.97, 1.03)); s.tune(W, "tpts:0:.85 vln:0:.7").counter("horns:60:.68 vla:60:.4").ost("vlc_s:48:.8 vla_s:60:.6", "12131213/12321231").bass("cb_s:0:.9 tuba_s:0:.55", "1..11.5.").stab("tbn_s:52:.6:3", "8..8..6."); war(s); s.hit("crash", 0, .8).hit("crash", 4, .5).fill("snare", 2, .85).run("vln:0:.6 flute:0:.4 clar:0:.4", "f5", 2)
    s = p.sec(Xc, dyn=(1, .95)); s.tune(X, "vln:0:.95 vla:-1:.7 flute:0:.4").under("horns:0:.62").counter("vlc:50:.68 bsn:50:.4").pad("tbns:52:.5:3").bass("cb:0:.8 tuba:0:.5", "1---5---/1---5-w-").ost("vla_s:62:.5", "1.231.23").drum("bass", "8...5...").drum("snare", "3.224.22").drum("timp", "7...5..."); s.hit("crash", 0, .8).hit("ride", 4, .5)
    # the low brass take the field, strings answer
    s = p.sec("Gm . Dm . Ebmaj7 . A A7", dyn=(.85, 1)); s.tune("d4:.5 g:1 g:.5 a bb:1 a:.5 | c5:1 bb:.5 a bb:1 g | f4:.5 a:1 a:.5 bb c5:1 bb:.5 | a:1 f d:2 | eb4:.5 g:1 g:.5 bb d5:1.5 | c5:1 bb g:2 | a4:1.5 a:.5 c#5:1 e | g:1.5 e:.5 c#:2", "tbns:0:.9 tuba:-1:.6 bsn:0:.4").ost("vln_s:74:.68 vla_s:62:.55", "..121.23/..123.21").bass(LOWS, "1..1..1.").drum("giant", "8..5.8.5").drum("snare", "..4...4./..4..444").pad("vln_t:76:.32:2"); s.fill("snare", 4, .8).swell(.75).roll(1, .7)
    # the theme of the White City in minor, broad above the running strings
    s = p.sec("Dm Gm/Bb Dm/A A Bb Gm Em7b5,A7 Dm", dyn=(.95, 1)); s.tune("a4:1 d5:1.5 e:.5 f:1 | g:1.5 f:.5 e:1 d | f:1.5 e:.5 d:1 a4 | e5:3 a4:1 | bb4:1 f5:1.5 e:.5 d:1 | bb4:1 d5 g:1.5 f:.5 | e:1 f:.5 g a:1 c#5 | d5:3 r:1", "tpts:0:.85 horns:-1:.8").counter("vln:76:.7 oboe:76:.4").ost("vlc_s:50:.75 vla_s:62:.6", "12321232").bass("cb_s:0:.9 tuba:0:.5", "1..1..5.").pad("tbns:52:.45:2"); war(s); s.hit("crash", 0, .8)
    s = p.sec("F Bb/D F/C C Dm Bb Gm7,C7 F", key="F major", dyn=(1, .8)); s.tune("c5:1 f:1.5 g:.5 a:1 | bb:1.5 a:.5 g:1 f | a:1.5 g:.5 f:1 c | g:3 c:1 | d:1 a:1.5 g:.5 f:1 | d:1 f bb:1.5 a:.5 | g:1 a:.5 bb c6:1 e5 | f:3 r:1", "vln:0:.95 tpt:0:.55 flute:0:.5").under("horns:0:.6").counter("vlc:52:.65").pad("vla:62:.45:2 tbns:54:.45:2").bass("cb:0:.8 tuba:0:.5", "1---5-w-").ost("vla_s:60:.45", "1.232.32").drum("timp", "7...5.5.").drum("snare", "4.224.22").drum("bass", "7......."); s.hit("crash", 0, .75)
    # breath: the field goes quiet
    s = p.sec("Dm . Bb/D . Gm/D . A7/C# .", dyn=(.55, .5)); s.tune("r:4 | r:2 a4:1 d5 | f:3 e:1 | d:2 bb4 | r:2 bb4:1 d5 | g:3 f:1 | e:4 | r:4", "clar:0:.7").pad("vln_t:74:.35:2 vla_t:62:.35 vlc:48:.45").bass("cb_p:0:.8 vlc_p:0:.6", "1...1...").drum("bass", "5......./4...3...").drum("snare", "......../......22", .8).ost("vla_p:62:.5", "..1..2../..1.3...")
    s = p.sec("Dm Dm/F Gm Gm/Bb Bb C A7 .", dyn=(.55, 1.05)); s.ost("vlc_s:50:.8 cb_s:38:.6", "1.111.11/1.1.1111").ost("vla_s:62:.65", "11211321").stab("horn_s:60:.65:3", "......../....7.../......7./..7..7.7").drum("snare", "2.222.22/2.222222/3.333333/44444444").drum("bass", "5...5.../5.5.5.5."); s.line("a4:4 | d5:4 | bb4:4 | d5:4 | f5:4 | g5:4 | a5:4 | c#6:4", "vln:0:.6 vla:-1:.5").fill("snare", 4, .95, 6).swell(.95).roll(2, .85).run("vln:0:.7 flute:0:.5 picc:1:.35 clar:0:.5", "b5", 2)
    # everybody, a step higher
    s = p.sec(Wc, up=2, dyn=(1.05, 1.05)); s.tune(W, "tpts:0:.95 horns:0:.85 vln:0:.85").under("tpt:0:.6").ost("vlc_s:48:.85 vla_s:60:.65", "12131213/12321231").bass("cb_s:0:.95 tuba_s:0:.6 vlc_s:0:.6", "1..11.5.").stab("tbn_s:52:.75:3", "8..8..7./8..8.7.7"); war(s, 1.05); s.hit("crash", 0, 1).hit("crash", 4, .6).hit("gong", 0, .35)
    s = p.sec(Xc, up=2, dyn=(1.08, 1.1)); s.tune(X, "vln:0:1 tpts:0:.85 picc:1:.35").under("horns:0:.75 oboe:0:.4").counter("vlc:52:.75 tbn:52:.6").pad("vox:67:.4:3 vla:62:.5:2").bass("cb:0:.9 tuba:0:.65", "1---5---/1---5-w-").ost("vla_s:62:.55", "12321232").drum("bass", "8...6...").drum("snare", "5.334.33/5.335.55").drum("timp", "8...5.6."); s.hit("crash", 0, 1).hit("crash", 2, .6).hit("crash", 4, .75).hit("crash", 6, .7).fill("snare", 4, .95)
    # the city itself, in major: the summit of the piece
    s = p.sec("E A/C# E/B B C#m A F#m7,B7 E", key="E major", dyn=(1.12, 1.1)); s.tune("b4:1 e5:1.5 f#:.5 g#:1 | a:1.5 g#:.5 f#:1 e | g#:1.5 f#:.5 e:1 b4 | f#5:3 b4:1 | c#5:1 g#5:1.5 f#:.5 e:1 | c#5:1 e a:1.5 g#:.5 | f#:1 g#:.5 a b:1 d#5 | e5:3 r:1", "tpts:0:1 horns:0:.9 vln:1:.75").under("tbn:0:.6 tpt:0:.6").counter("oboe:76:.5 clar:76:.5").pad("vox:68:.5:3 vla:64:.5:2 tbns:54:.6:3").bass("cb:0:.9 vlc:0:.8 tuba:0:.7", "1---5-w-").drum("timp", "8..58.6.").drum("snare", "5.335.33/5.335.55").drum("bass", "9...6..."); s.hit("crash", 0, 1).hit("crash", 4, .8).hit("gong", 0, .4)
    # back down to the running strings the piece begins with
    s = p.sec("Em C Am B7 Gm . Em7b5 A7", key="D minor", dyn=(1, .6)); s.ost("vlc_s:50:.85 vla_s:62:.6", "1.121.13").bass("cb_s:0:.9 tuba_s:0:.4", "1..1..1.").drum("giant", "8..5..5.").drum("snare", "4.334.33/3.223.22").stab("tbn_s:50:.65:3 horn_s:60:.55:3", "8......./8..7..../8......./7..7..7."); s.tune("r:1 e5 g b | c6:2 b5:1 a | c6:1.5 b5:.5 a:1 e | f#:2 d#:2 | d5:2 bb4:1 d5 | g5:3 d:1 | e:2 bb4:2 | a4:4", "vln:0:.75 vla:-1:.55"); s.hit("crash", 0, .6)
    return p


def siege():
    p = Piece(120, 4, "C minor", 3, "Human siege: Stone and Iron"); ram = lambda s, k=1: s.drum("giant", "9..5..8./9..5.68.", k).drum("bass", "9.......", k).drum("anvil", "......../....5...", k)
    s = p.sec("Cm . Ab . Cm . Dbmaj7 G", dyn=(.6, .9)); ram(s, .8); s.bass(LOWS, "1..1..1./1..1.11."); s.stab("tbn_s:48:.75:3", "......../......7./......../....7.8.").ost("piano:36:.5", "1......."); s.line("c4:4 | g4:3 f:1 | ab4:4 | c5:3 bb4:1 | c5:4 | eb5:3 d:1 | db5:4 | b4:4", "horns:-1:.65 vlc:-1:.5").swell(.7)
    s = p.sec("Cm Fm/C Cm G/B Ab Fm Dm7b5,G Cm", dyn=(.92, .98)); ram(s); s.tune("g4:1 c5:1.5 d:.5 eb:1 | f:1.5 eb:.5 d:1 c | eb:1.5 d:.5 c:1 g4 | d5:3 g4:1 | ab4:1 eb5:1.5 d:.5 c:1 | ab4:1 c5 f:1.5 eb:.5 | d:1 eb:.5 f g:1 b4 | c5:3 r:1", "tbns:0:.9 horns:-1:.85 tuba:-1:.5").ost("vlc_s:48:.82 vla_s:60:.62", "11311131/11311321").bass("cb_s:0:.95 vlc_s:0:.5", "1..1..1.").drum("snare", "..3...33/..3.3333"); s.hit("crash", 0, .7)
    s = p.sec("Eb Bb/D Cm Gm Ab Eb/G Fm7 G", dyn=(.95, 1.02)); ram(s); s.tune("g5:1.5 ab:.5 bb:2 | f:1.5 g:.5 bb4:2 | c5:1 eb g:1.5 f:.5 | d:3 g:1 | ab:1 c6:1.5 bb5:.5 ab:1 | g:1.5 f:.5 eb:2 | ab:1 g f eb | d:3 b4:1", "vln:0:.95 tpt:0:.55 vla:-1:.6").under("horns:0:.65").counter("vlc:53:.7 bsn:53:.4").bass("cb:0:.9 tuba:0:.6", "1---5---/1---5-w-").pad("tbns:53:.5:3").ost("vla_s:60:.45", "12321232").drum("timp", "8...6.6.").drum("snare", "4.224.22/4.224.44"); s.hit("crash", 0, .8).fill("snare", 2, .8)
    # the ram swings, brass call to each other from left and right
    s = p.sec("Cm . Db . Cm . Db G", dyn=(.8, 1)); ram(s, 1.05); s.tune("g4:.5 c5:1 c:.5 d eb:1 d:.5 | c:4 | ab4:.5 db5:1 db:.5 eb f:1 eb:.5 | db:4 | g4:.5 c5:1 c:.5 d eb:1 f:.5 | g:4 | ab:1 f db ab4 | b4:2 d5", "horns:0:.9"); s.line("r:4 | r:.5 g4:1 g:.5 ab bb:1 ab:.5 | g:4 | r:.5 ab4:1 ab:.5 bb c5:1 bb:.5 | ab:2 r | r:.5 eb5:1 eb:.5 f g:1 f:.5 | f:4 | g:2 g", "tpts:0:.8").ost("vlc_s:48:.8", "1.111.12").ost("vln_t:75:.45", "1-------/3-------").bass("cb_s:0:.95 tuba_s:0:.6", "1..1..1.").drum("snare", "......../..222222/......../..333333"); s.swell(.7)
    s = p.sec("Fm Fm/Ab Bb7 Bb7/D Eb Ab Dm7b5 G", dyn=(1, .85)); ram(s, .9); s.tune("c5:1.5 db:.5 c:1 f | ab:3 g:1 | f:1.5 g:.5 f:1 bb | ab:3 f:1 | g:1.5 ab:.5 g:1 eb | c6:3 bb5:1 | ab:1 f d c | b4:2 d5", "vln:0:.9 vla:-1:.7 clar:0:.4").counter("horns:58:.62").pad("tbns:51:.5:3").ost("vlc_s:48:.7", "1.232.32").bass("cb:0:.9 tuba:0:.5", "1---1-w-").drum("timp", "7...5..."); s.hit("ride", 0, .6)
    # men under the wall: only drums, low strings, one horn
    s = p.sec("Cm . Ab/C . Fm/C . G/B .", dyn=(.62, .58)); s.drum("giant", "7..4..5.").drum("hand", "..3..3.3").bass("cb_p:0:.9 vlc_p:0:.8", "1..1..1."); s.tune("r:4 | r:1 g4 c5 d | eb:3 d:1 | c:4 | r:1 ab4 c5 f | eb:2 d:1 c | d:4 | r:4", "horn:0:.7").pad("vla_t:60:.42:2 vln_t:72:.32:2").toll(.35, 4)
    s = p.sec("Cm Cm/Eb Fm Fm/Ab Ab Bb G .", dyn=(.6, 1.08)); ram(s, .85); s.ost("vlc_s:48:.85 vla_s:60:.7", "11211121/11211321").bass("cb_s:0:.9", "1.1.1.1."); s.line("g4:4 | c5:4 | c5:4 | f5:4 | eb5:4 | f5:4 | g5:4 | b5:4", "vln:0:.65 vla:-1:.6 horns:-1:.55").drum("snare", "2.222.22/2.222222/3.333333/44444444").stab("tpt_s:67:.6:3", "......../......../......7./..7..7.7"); s.fill("snare", 4, .95, 6).swell(.95).roll(2, .9).run("vln:0:.7 flute:0:.5 clar:0:.5", "a5", 2)
    s = p.sec("Cm Fm/C Cm G/B Ab Fm Dm7b5,G Cm", up=2, dyn=(1.08, 1.08)); ram(s, 1.1); s.tune("g4:1 c5:1.5 d:.5 eb:1 | f:1.5 eb:.5 d:1 c | eb:1.5 d:.5 c:1 g4 | d5:3 g4:1 | ab4:1 eb5:1.5 d:.5 c:1 | ab4:1 c5 f:1.5 eb:.5 | d:1 eb:.5 f g:1 b4 | c5:3 r:1", "tpts:0:1 horns:0:.9 tbns:-1:.8").counter("vln:77:.8 flute:77:.5 oboe:77:.4").ost("vla_s:62:.65 vlc_s:50:.8", "12321232").bass("cb_s:0:.95 tuba:0:.7", "1..1..1.").pad("vox:67:.45:3").drum("snare", "5.335.33/5.335.55").drum("timp", "8..5..8."); s.hit("crash", 0, 1).hit("crash", 4, .7).hit("gong", 0, .4)
    s = p.sec("Bb F/A Gm Dm Eb Bb/D Cm7 A7", key="D minor", dyn=(1.1, 1)); ram(s, 1.05); s.tune("d5:1 f bb:1.5 a:.5 | a:2 c6:1 a5 | bb:1.5 a:.5 g:1 d | f:3 d:1 | g:1 bb eb6:1.5 d:.5 | d6:2 bb5:1 f | g:1 eb c eb | e:2 c#", "vln:0:1 tpts:0:.85 flute:0:.5").under("horns:0:.75").counter("vlc:53:.75 tbn:53:.55").pad("vox:67:.45:3 vla:62:.5:2").bass("cb:0:.9 tuba:0:.65", "1---5-w-").drum("snare", "5.334.33").drum("timp", "8...5.6."); s.hit("crash", 0, 1).hit("crash", 4, .8)
    s = p.sec("Dm . Bb Gm Eb . G .", key="C minor", dyn=(.95, .62)); ram(s, .85); s.bass(LOWS + " tuba_s:0:.5", "1..1..1."); s.tune("a4:1 d5:1.5 e:.5 f:1 | e:1.5 d:.5 a4:2 | bb4:1 d5 f:1.5 d:.5 | g:3 r:1 | bb4:1 eb5:1.5 f:.5 g:1 | f:1.5 eb:.5 bb4:2 | b4:1 d5 g:1.5 f:.5 | d:4", "horns:0:.75 vla:0:.55").pad("vln_t:74:.35:2").stab("tbn_s:50:.6:3", "8......./......6.")
    return p


def march():
    p = Piece(104, 4, "G major", 4, "Human march: The King's Road"); step = lambda s, k=1: s.drum("snare", "5...3.335...3.33/5...3.335.335533", k).drum("bass", "8...5...", k)
    s = p.sec("G . C/G D/G", dyn=(.55, .7)); step(s, .7); s.bass("cb_p:0:.8 bsn_s:0:.6", "1.5.1.5."); s.line("r:4 | r:2 d5:.75 d:.25 d:1 | e5:2 r | r:1 d5:.75 d:.25 d:1 d", "tpt_m:0:.5")
    s = p.sec("G D/F# Em D C G/B Am7,D7 G", dyn=(.72, .78)); step(s, .8); s.tune("d5:.75 g:.25 g:1 a:.75 b:.25 b:1 | a:.75 g:.25 f#:1 d:2 | e:.75 f#:.25 g:1 b:.75 a:.25 g:1 | f#:3 d:1 | e:.75 f#:.25 g:1 c6:1.5 b5:.5 | b:.75 a:.25 g:1 d:2 | c:1 e d f# | g:3 r:1", "flute:0:.72 picc:1:.4").under("clar:0:.5").bass("cb_p:0:.8 bsn_s:0:.7", "1.5.1.5.").stab("horn_s:60:.45:3", "..5...5.").drum("triangle", "4.......", .8)
    s = p.sec("G D/F# Em D C G/B Am7,D7 G", dyn=(.85, .92)); step(s); s.tune("d5:.75 g:.25 g:1 a:.75 b:.25 b:1 | a:.75 g:.25 f#:1 d:2 | e:.75 f#:.25 g:1 b:.75 a:.25 g:1 | f#:3 d:1 | e:.75 f#:.25 g:1 c6:1.5 b5:.5 | b:.75 a:.25 g:1 d:2 | c:1 e d f# | g:3 r:1", "tpts:0:.8 clar:0:.4").under("tpt:0:.55").counter("vlc:55:.6 horn:55:.5").bass("cb_s:0:.85 tuba_s:0:.7", "1.5.1.5.").stab("horn_s:60:.55:3 tbn_s:52:.4:3", "..5...5.").drum("timp", "7...5..."); s.hit("crash", 0, .55).fill("snare", 1, .8, 8)
    # the road over the hills: the White City theme, long bows over the same step
    s = p.sec("Em Bm C G Am G/B C,D D", dyn=(.85, .95)); step(s, .75); s.tune("b4:1 e5:1.5 f#:.5 g:1 | f#:1.5 e:.5 d:2 | e:1 g c6:1.5 b5:.5 | b:3 g:1 | a:1.5 b:.5 c6:1 a5 | b:1.5 a:.5 g:1 d | e:1 g f# a | d:3 r:1", "vln:0:.85 vlc:-1:.65").counter("horns:60:.6").pad("vla:62:.45:2 bsn:48:.45").bass("cb:0:.8 tuba:0:.4", "1---5---/1---5-w-").arp("harp:62:.4", 8)
    s = p.sec("G C/E G/D D Em C A7 D", dyn=(.95, 1)); step(s); s.tune("d5:1 g:1.5 a:.5 b:1 | c6:1.5 b5:.5 a:1 g | b:1.5 a:.5 g:1 d | a:3 d:1 | e:1 b:1.5 a:.5 g:1 | e:1 g c6:1.5 b5:.5 | a:1 b:.5 c# d6:1 c#:1 | d:3 r:1", "tpts:0:.85 vln:0:.75").under("horns:0:.65").bass("cb_s:0:.85 tuba:0:.55", "1.5.1.5w").ost("vla_s:62:.55", "12321232").stab("tbn_s:53:.55:3", "7...6.6.").drum("timp", "8...5.5."); s.hit("crash", 0, .7).hit("crash", 4, .45)
    # rest at a brook
    s = p.sec("Bb F/A Gm D Eb Bb/D Cm D7", key="G minor", dyn=(.62, .7)); s.tune("d5:.75 f:.25 bb:1 a:.75 g:.25 f:1 | a:1.5 g:.5 f:2 | g:.75 a:.25 bb:1 d6:1 c:.5 bb5:.5 | a:3 f#:1 | g:.75 f:.25 eb:1 g:1.5 bb:.5 | bb:.75 a:.25 f:1 d:2 | eb:1 c g f | f#:2 a:1 c6", "oboe:0:.75").under("clar:0:.5").bass("vlc_p:0:.75 cb_p:0:.7", "1...5...").drum("snare", "3...2.22", .6).drum("tamb", "..3...3.", .8).pad("vla:60:.35:2 horn:53:.35"); s.swell(.6).run("vln:0:.5 clar:0:.45", "d5", 1)
    s = p.sec("G D/F# Em D C G/B Am7,D7 G", dyn=(1, 1.08)); step(s, 1.1); s.tune("d5:.75 g:.25 g:1 a:.75 b:.25 b:1 | a:.75 g:.25 f#:1 d:2 | e:.75 f#:.25 g:1 b:.75 a:.25 g:1 | f#:3 d:1 | e:.75 f#:.25 g:1 c6:1.5 b5:.5 | b:.75 a:.25 g:1 d:2 | c:1 e d f# | g:3 r:1", "tpts:0:.95 vln:0:.85 picc:1:.4").under("tpt:0:.6 vla:0:.5"); s.line("d4:1 g:1.5 a:.5 b:1 | a:1.5 g:.5 f#:2 | g:1.5 a:.5 b:1 e | d:3 d:1 | e:1 g c5:1.5 b4:.5 | b:1.5 a:.5 g:1 d | e:2 f# | g:3 r:1", "horns:0:.8 vlc:0:.6").bass("cb_s:0:.9 tuba:0:.65", "1.5.1.5.").pad("tbns:54:.5:3").drum("timp", "8...6.6."); s.hit("crash", 0, .9).hit("crash", 2, .4).hit("crash", 4, .7)
    s = p.sec("G . C/G D/G", dyn=(.8, .55)); step(s, .75); s.bass("cb_p:0:.8 tuba_s:0:.4", "1.5.1.5."); s.line("b4:2 d5 | g:4 | g:2 e | f#:4", "horns:0:.6").hit("triangle", 0, .5)
    return p


def day():
    p = Piece(66, 4, "G major", 5, "Meadow: Evening Fields"); h = lambda s, v=.45: s.arp("harp:58:%.2f" % v, 8, "wide", 3)
    s = p.sec("Gadd9 . Cmaj7 .", dyn=(.6, .65)); h(s); s.pad("vln:74:.3:2 vla:62:.3:2")
    s = p.sec("G Em7 Cmaj7 D . G", dyn=(.65, .72)); h(s); s.pad("vla:62:.35:2 vlc:50:.4"); s.tune("r:1 d5 g:1.5 a:.5 | b:3 r:1 | r:1 g5 e:1.5 d:.5 | d:3 r:1 | r:4 | r:2 d5:1 e:1", "flute_e:0:.62")
    s = p.sec("Am7 D G/B C Am Dsus4,D G .", dyn=(.7, .75)); h(s, .4); s.pad("vln:72:.32:2 vla:60:.36:2 vlc:50:.4").bass("cb:0:.45", "1-------"); s.tune("e5:1 c a4:2 | r:4 | b4:1 d5 g:2 | e:3 r:1 | c5:1.5 d:.5 e:1 a:1 | g:2 f# | g:4 | r:4", "clar:0:.62"); s.line("r:4 | r:1 a5 f#:2 | r:4 | r:2 g5:1 e | r:4 | r:4 | r:1 b5 d6:2 | b5:4", "oboe:0:.4")
    s = p.sec("Ebmaj7 . Cm7 . Bbmaj7 . D .", key="G minor", dyn=(.68, .72)); s.pad("vln:74:.35:2 vla:62:.38:2 vlc:50:.45 horn_m:55:.3").bass("cb:0:.45", "1-------"); h(s, .35); s.tune("r:2 bb4:1 eb5 | g:3 f:1 | eb:2 c | r:4 | r:2 bb4:1 d5 | f:3 a:1 | f#:4 | r:4", "horn:0:.5"); s.hit("chimes", 6, .35)
    s = p.sec("G D/F# Em C G/D D7 G . ", dyn=(.75, .8)); h(s, .42); s.tune("d5:1 g:1.5 a:.5 b:1 | a:2 f#:1 d | g:3 b4:1 | e5:2 g | b:1.5 a:.5 g:1 d | e:1 f#:1 a:2 | g:4 | r:4", "solo:0:.62").pad("vla:60:.38:2 vlc:50:.45").bass("cb:0:.5", "1-------").counter("clar:62:.36")
    s = p.sec("Cadd9 . G/B . Am7 . Dsus4 D", dyn=(.7, .62)); s.pad("vln:74:.32:2 vla:62:.36:2 vlc:52:.4"); h(s, .4); s.tune("r:4 | e5:1 g d6:2 | r:4 | d5:1 g b:2 | r:4 | c5:1 e b:1.5 a:.5 | a:4 | r:4", "flute_e:0:.5"); s.line("r:2 g4:1 e | r:4 | r:2 g4:1 d | r:4 | r:2 e4:1 c | r:4 | r:2 g4 | f#:4", "bsn:0:.4")
    s = p.sec("Gadd9 . Em7 . Cmaj7 .", dyn=(.6, .55)); h(s, .4); s.pad("vla:62:.32:2 vlc:50:.36"); s.tune("r:4 | r:1 d5 g:2 | b:2 a:1 g | r:4 | r:2 e5:1 g | d:4", "clar:0:.45")
    return p


def night():
    p = Piece(58, 4, "E minor", 6, "Night watch on the wall"); 
    s = p.sec("Emadd9 . . .", dyn=(.6, .6)); s.pad("vlc:47:.42:2 vla:59:.3:2"); s.hit("ride", 1, .22).toll(.3, 4); s.line("r:4 | r:4 | r:2 b4 | f#5:4", "horn_m:0:.42")
    s = p.sec("Em C G/B Bsus4 B", dyn=(.62, .68)); s.pad("vla:59:.34:2 vlc:47:.4").bass("cb:0:.45", "1-------"); s.tune("b4:1 e5:2 f#:1 | g:3 r:1 | d:1.5 c:.5 b4:2 | r:1 b4 c5 e | d#:4", "clar:0:.6").arp("harp:52:.35", 4, "up", 4)
    s = p.sec("Am Em/G F#m7b5 B Em . ", dyn=(.68, .7)); s.pad("vln:70:.3:2 vla:59:.36:2 vlc:47:.4").bass("cb:0:.45", "1-------"); s.tune("c5:1.5 b4:.5 a:1 e5 | g:2 f#:1 e | a4:1 c5 e:1.5 c:.5 | b4:4 | r:4 | r:4", "vlc:-1:.68"); s.arp("harp:52:.32", 4, "up", 4); s.line("r:4 | r:4 | r:4 | r:2 f#5:1 a | g:3 r:1 | e:4", "oboe:0:.4")
    s = p.sec("Cmaj7 . Am7 . D/F# . Gmaj7 .", key="G major", dyn=(.65, .74)); s.pad("vln:74:.3:2 vla:62:.34:2 vox:67:.2:2 vlc:50:.38"); s.tune("r:2 e5:1 g | b:3 a:1 | g:2 e | r:4 | r:2 f#5:1 a | d6:3 c:1 | b5:4 | r:4", "vln:0:.5 flute:0:.3").bass("cb:0:.42", "1-------").arp("harp:60:.32", 6, "wide", 4)
    s = p.sec("Em Bm/D C G/B Am B Em .", dyn=(.72, .66)); s.tune("e4:1 b:1.5 a:.5 g:1 | f#:1.5 e:.5 d:2 | e:1 g c5:1.5 b4:.5 | b:3 r:1 | c5:1 a4 e:1 a | f#:2 d#:2 | e:4 | r:4", "horn:0:.55").pad("vla:62:.34:2 vlc:47:.4 vln:71:.26").bass("cb:0:.45", "1-------"); s.line("r:4 | r:2 f#5:1 d | r:4 | r:1 d5 g:2 | r:4 | r:2 a5:1 f# | g:3 r:1 | b4:4", "clar:0:.38").toll(.25, 8, 6)
    s = p.sec("Cmaj7 . F#m7b5 . B7 . Emadd9 . . .", dyn=(.62, .5)); s.pad("vla_t:60:.26 vlc:47:.4 vla:55:.3"); s.arp("harp:52:.32", 4, "up", 4); s.tune("r:4 | r:2 g4:1 b | e5:3 c:1 | a4:4 | r:2 b4:1 c5 | d#:2 f# | e:4 | r:4 | r:4 | r:4", "clar:0:.5"); s.hit("ride", 7, .2)
    return p


def sneak():
    p = Piece(84, 4, "D minor", 7, "Human stealth: Under the Wall"); creep = lambda s, k=1: s.drum("hand", "4.....2./3...2.2.", k).drum("log", "..2...2./....2..3", k)
    s = p.sec("Dm . Bb/D . Dm . A7/C# .", dyn=(.55, .65)); creep(s); s.bass("cb_p:0:.9 vlc_p:0:.6", "1..1..../1..1..5.").pad("vla_t:62:.28 vln_t:74:.2"); s.line("r:4 | r:4 | r:3 f4:.5 e | d:4 | r:4 | r:3 f4:.5 g | e:4 | r:4", "bsn:0:.55")
    s = p.sec("Dm . Gm/D . Bb . Em7b5 A7", dyn=(.65, .72)); creep(s); s.bass("cb_p:0:.9 vlc_p:0:.6", "1..1..5."); s.tune("r:.5 a4 d5 r e:1 f | r:.5 e5 d r a4:2 | r:.5 bb4 d5 r f:1 g | r:.5 f5 d r bb4:2 | r:.5 d5 f r g:1 bb | a:1.5 g:.5 f:2 | r:.5 e5 g r bb:1 g | e:2 c#", "clar:0:.62").pad("vla_t:62:.32:2").ost("vla_p:62:.42", "......1./..2...3.")
    s = p.sec("Gm . Dm . Eb . A .", dyn=(.7, .62)); creep(s, .9); s.bass("cb_p:0:.85", "1.....1.").pad("vln_t:75:.28:2 vlc:48:.36 vla_t:62:.3"); s.tune("bb4:3 d5:1 | c:1.5 bb4:.5 g:2 | a4:3 d5:1 | f:1.5 e:.5 d:2 | bb4:3 eb5:1 | g:2 bb4 | c#5:3 e:1 | a4:4", "horn_m:0:.58"); s.line("r:4 | r:2 g5:.5 f r:1 | r:4 | r:2 a5:.5 f r:1 | r:4 | r:2 bb5:.5 g r:1 | r:4 | r:1 e5:.5 c# r:2", "flute_s:0:.5").hit("bow", 4, .3)
    s = p.sec("Dm Dm/C Bb Bb/A Gm Gm/F Em7b5 A", dyn=(.6, .85)); creep(s, 1.1); s.bass("vlc_p:0:.8 cb_p:0:.9", "1.1.1.1.").ost("vla_s:62:.3", "..1...1./..1..21.").pad("vln_t:74:.3:2"); s.tune("d5:1 e:.5 f a4:2 | g5:1 f:.5 e c:2 | d5:1 e:.5 f bb:2 | a:1.5 g:.5 f:2 | bb4:1 c5:.5 d g:2 | f:1.5 e:.5 d:2 | e:1 f:.5 g bb:1 g | c#:4", "oboe:0:.6 vla:-1:.35").drum("snare", "......../....2.22", .7).swell(.45)
    s = p.sec("Dm . . . Bb . A .", dyn=(.55, .5)); creep(s, .75); s.bass("cb_p:0:.9", "1......."); s.pad("vlc:46:.35 vla_t:60:.26"); s.hit("gong", 0, .22); s.line("r:4 | r:3 a4:.5 d5 | e:3 r:1 | r:4 | r:3 bb4:.5 d5 | f:3 r:1 | e:4 | r:4", "clar:0:.45")
    return p


def win():
    p = Piece(112, 4, "D major", 8, "Human victory")
    s = p.sec("D G/B D/A A Bm G Em7,A7 D .", dyn=(1, 1.1)); s.tune("a4:1 d5:1.5 e:.5 f#:1 | g:1.5 f#:.5 e:1 d | f#:1.5 e:.5 d:1 a4 | e5:3 a4:1 | b4:1 f#5:1.5 e:.5 d:1 | b4:1 d5 g:1.5 f#:.5 | e:1 f#:.5 g a:1 c#6 | d6:4 | r:4", "tpts:0:.95 vln:0:.85 horns:-1:.85").under("tpt:0:.6").counter("clar:74:.5 oboe:74:.45").pad("vla:62:.5:2 tbns:54:.55:3 vox:67:.35:3").bass("vlc:0:.8 cb:0:.8 tuba:0:.6", "1---5-w-/1---5-w-/1---5-w-/1---5-w-/1---5-w-/1---5-w-/1---5-w-/1-------/........").drum("timp", "8..58.5./8..58.5./8..58.5./8..58.5./8..58.5./8..58.5./8..58.5./9......./........").drum("snare", "4.334.33/4.334.33/4.334.33/4.335.55/4.334.33/4.334.33/5.555555/9......./........"); s.hit("crash", 0, .9).hit("crash", 7, 1).toll(.4, 7)
    s.last("horns:62:.8:3 tbns:54:.8:3 vln:78:.8:2 cb:36:.8 timp_r:38:.7", 6, 7)
    return p


def lose():
    p = Piece(66, 4, "D minor", 9, "Human defeat")
    s = p.sec("Dm Gm/D Dm A Bb Dm", dyn=(.9, .6)); s.tune("a4:1 d5:1.5 e:.5 f:1 | g:1.5 f:.5 e:1 d | f:1.5 e:.5 d:1 a4 | c#5:3 a4:1 | bb4:1 f5:1.5 e:.5 d:1 | d:4", "horn:-1:.6 vlc:-1:.7").pad("vla:58:.45:2 vln:69:.32:2").bass("cb:0:.8", "1-------").drum("bass", "5......."); s.toll(.4, 3).last("clar:62:.4:2 vlc:50:.5:2 cb:38:.6", 6)
    return p


L = {"loop": False, "tune": 1}
PIECES = {"H-T10": (town, "Human town: The White City", 2.6), "H-T11": (battle, "Battle: Banners Forward", 2.0), "H-T12": (siege, "Human siege: Stone and Iron", 2.4), "H-T13": (march, "Human march: The King's Road", 2.0), "H-T14": (day, "Meadow by day: Evening Fields", 3.0),
          "H-T15": (night, "Meadow by night: Watch on the Wall", 3.4), "H-T16": (sneak, "Human stealth: Under the Wall", 2.6), "H-T17": (win, "Human victory", 2.8, L), "H-T18": (lose, "Human defeat", 3.2, L)}
