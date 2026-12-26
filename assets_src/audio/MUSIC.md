# Music

Written in `music_*.py`, kept as LMMS projects in `lmms/`, played by `orchestra.py`. Render all: `python3 assets_src/audio/build_music.py game/assets`. For sound inside LMMS run `soundfont.py` once. The LMMS SoundFont player and `orchestra.py` were compared on the same 8 bars: `orchestra.py` is brighter (1250 against 670 Hz), 10 dB wider, uses round robins and strengths, so it makes the game files; LMMS renders only the quiet synthesizer pads.

Themes: **The White City** (men, `music_human.py` A), **Silver Boughs** (elves, A), **The Bell Below** (dead, A). Each has a B part and a battle dress W.

| ID | Name | Use | Key | Quarters a minute | Length | Form, 4 to 8 bars each |
|---|---|---|---|---|---|---|
| H-T10 | Human town: The White City | calm, proud town | D major | 92 | 3:18 | horn call; theme oboe / flute+violins; B solo violin; theme horns; dark middle clarinet; tutti climax; B; quiet horn |
| H-T11 | Battle: Banners Forward | battle | D minor | 146 | 2:51 | build; theme horns, trumpets; broad B strings; low brass; White City in minor, then F major; breath; build; theme and B a step higher; climax E major; back |
| H-T12 | Human siege: Stone and Iron | siege, heavier than battle | C minor | 120 | 2:40 | ram; theme low brass; B strings; brass call left and right; strings; under the wall; build; tutti a step higher; climax; back |
| H-T13 | Human march: The King's Road | march | G major | 104 | 2:09 | drums; theme flute+piccolo, trumpets; White City in long bows; tutti; brook in G minor (oboe); tutti with the City below; drums |
| H-T14 | Meadow by day: Evening Fields | by day, sparse | G major | 66 | 2:55 | harp; flute; clarinet with oboe; horn in Eb; solo violin; flute with bassoon; clarinet |
| H-T15 | Meadow by night: Watch on the Wall | by night, sparse; also a draw | E minor | 58 | 2:50 | bell and horn far off; clarinet; cellos; violins in C; horn; clarinet |
| H-T16 | Human stealth: Under the Wall | stealth, tense | D minor | 84 | 1:54 | plucked bass; clarinet; muted horns, flute; oboe and violas swell; empty |
| H-T17 | Human victory | victory | D major | 112 | 0:19 | theme tutti, ringing chord |
| H-T18 | Human defeat | defeat | D minor | 66 | 0:22 | theme in minor, horn and cellos |
| E-T10 | Elven town: Silver Boughs | calm, proud town | E dorian, 6/8 | 88 | 2:27 | harp and glass; flute; oboe with violin; B violin; tutti; other light (C, Ab, F) clarinet; violin; B tutti; flute |
| E-T11 | Elven battle: Storm of Leaves | battle | E minor | 150 | 2:46 | build; theme violin, strings; B horns; plucked strings and rushing woodwind; horns and cellos; Silver Boughs; magic rest; build; theme and B a step higher; climax; violin |
| E-T12 | Elven siege: Roots Break Stone | siege, heavier than battle | B minor | 118 | 2:26 | drums and horns; theme horns; B violins; the trees walk (low brass); violin; magic rest; build; tutti a half step higher; B; back |
| E-T13 | Elven march: The Green Road | march | D dorian | 112 | 2:09 | harp; theme piccolo+flute; violin; B horns; a step higher; oboe rest; tutti; clarinet |
| E-T14 | Forest by day: Light through Leaves | by day, sparse | D major | 60 | 2:48 | harp, birds in flute; flute; clarinet with oboe; violin in Bb and F; violins; oboe |
| E-T15 | Forest by night: Fireflies | by night, sparse; also a draw | B minor | 54 | 2:58 | glass; flute; clarinet with choir colour; violin in D; muted horn; flute |
| E-T16 | Elven stealth: Between the Trees | stealth, tense | A dorian, 6/8 | 92 | 1:50 | plucked; flute; oboe over strange chords; short violin; muted horn; marimba, flute; clarinet |
| E-T17 | Elven victory | victory | E dorian | 116 | 0:19 | theme tutti, ringing E major |
| E-T18 | Elven defeat | defeat | E minor | 62 | 0:23 | theme solo violin, harp |
| N-T10 | Necropolis: The Bell Below | calm, proud town | C harmonic | 72 | 2:47 | bell and organ; theme organ, cellos; B fiddle; organ and brass tutti; oboe; fiddle, bell |
| N-T11 | Necropolis battle: Dance of Bones | battle | C harmonic | 156 | 2:28 | fiddle starts; theme fiddle, violins; B trumpets; low woodwind against fiddle; strings; bell theme in brass; empty; build; theme and B a half step higher; fiddle |
| N-T12 | Necropolis siege: The Dead Do Not Tire | siege, heavier than battle | C minor | 108 | 2:40 | hammers and bell; theme low brass; B violins; low brass falling; strings; empty; build; organ and brass tutti a step higher; back |
| N-T13 | Necropolis march: The Long Column | march | C minor | 84 | 2:00 | tread; theme bassoon, horns; B fiddle; tutti a step higher; muted horn |
| N-T14 | Dead land by day: Ash and Wind | by day, sparse | C phrygian | 54 | 2:58 | bowed cymbal, dark pad; clarinet; fiddle; bassoon in Bb minor; theme cellos; flute |
| N-T15 | Dead land by night: What Sleeps Beneath | by night, sparse; also a draw | D harmonic | 50 | 2:48 | pad and low voices; organ; violas with low piano; fiddle; muted horn |
| N-T16 | Necropolis stealth: Among the Graves | stealth, tense | C phrygian | 76 | 2:00 | bones, bowed cymbal; bassoon; fiddle; clarinet swell; muted horn |
| N-T17 | Necropolis victory | victory | C harmonic | 92 | 0:23 | organ and brass, C minor |
| N-T18 | Necropolis defeat | defeat | C harmonic | 58 | 0:25 | theme cellos and organ, bell |
| X-T10 | Neon Knights: title theme | title, once at the start of the game | D minor | 94 | 2:28 | bell of the dead (organ); Silver Boughs (flute); White City (horns); war drums; all three themes at once; B strings; White City climax D major; dark turn back |
