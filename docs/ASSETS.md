# Asset register

Every third-party or generated asset must be listed here before it is used. ID rules: SPEC section 14. Per-asset name, source and triangles: `game/assets/shared/*.json` and `game/assets/<people>/units/meta.json`, shown in the viewer (`./viewer.sh`).

## Third-party sources

All packs are by Quaternius, licence CC0 1.0 (checked in each pack's licence file), free "Standard" versions. Raw packs are not in git; fetch them with `scripts/fetch_pack.py`.

| Pack | URL | Used for |
|---|---|---|
| Universal Base Characters | https://quaternius.itch.io/universal-base-characters | Body, face, skin, skeleton |
| Modular Character Outfits - Fantasy | https://quaternius.itch.io/modular-character-outfits-fantasy | Peasant and ranger clothes |
| Universal Animation Library 1 | https://quaternius.itch.io/universal-animation-library | Movement, hit, death, spell clips |
| Universal Animation Library 2 | https://quaternius.itch.io/universal-animation-library-2 | Sword, shield, zombie clips |
| Stylized Nature MegaKit | https://quaternius.itch.io/stylized-nature-megakit | X-P01 to X-P10 |
| Medieval Village MegaKit | https://quaternius.itch.io/medieval-village-megakit | X-P14; buildings later |
| Fantasy Props MegaKit | https://quaternius.itch.io/fantasy-props-megakit | X-P11 to X-P13, X-P15 to X-P18 |
| Animals from OpenGameArt (all CC0; prepared by `assets_src/units/animals/prepare.py`) | https://opengameart.org/content/rigged-horse (Lyndon), https://opengameart.org/content/animated-animales-low-poly (Quaternius), https://opengameart.org/content/vampire-bat-animated | Horses and ghost horses, eagle, bats |
| Ground and rock pictures from Poly Haven (CC0): leafy_grass, brown_mud_leaves_01, rocks_ground_02, cliff_side, rock_face_03, medieval_blocks_02, sparse_grass, forest_ground_04, brown_mud_rocks_01, rock_boulder_cracked, dry_mud_field_001, mud_cracked_dry_03, snow_02 | https://polyhaven.com/a/ and the name | X-P20 and the fine ground |

## The author's own

| File | Note |
|---|---|
| `game/ui/art/author.png` | author's logo, all rights by the author |

## Recordings

All from OpenGameArt, CC0 (licence shown on each page). `scripts/fetch_sounds.py` downloads everything except the first one, whose files belong in `assets_src/packs/oga-male-grunts/x/`.

- Voices: [Male Grunt/Yelling sounds](https://opengameart.org/content/male-gruntyelling-sounds), [Female RPG Voice Starter Pack](https://opengameart.org/content/female-rpg-voice-starter-pack), [Female Hurt Grunts & Groans](https://opengameart.org/content/female-hurt-grunts-groans)
- Steel: [Fantasy Weapons and Apparel](https://opengameart.org/content/fantasy-weapons-and-apparel-sfx-library), [20 Sword Sound Effects](https://opengameart.org/content/20-sword-sound-effects-attacks-and-clashes), [RPG Sound Pack](https://opengameart.org/content/rpg-sound-pack)
- Blows: [Punch](https://opengameart.org/content/punch), [Impact](https://opengameart.org/content/impact), [Ripping Into Meat](https://opengameart.org/content/ripping-into-meat), [10 Impact/Shield Blocks](https://opengameart.org/content/10-impactshield-blocks), [35 wooden cracks](https://opengameart.org/content/35-wooden-crackshitsdestructions)
- Bow and swings: [Battle Sound Effects](https://opengameart.org/content/battle-sound-effects), [Swishes](https://opengameart.org/content/swishes-sound-pack)
- Steps: [Fantozzi's Footsteps](https://opengameart.org/content/fantozzis-footsteps-grasssand-stone), [Metal footsteps](https://opengameart.org/content/metal-footsteps-on-concrete), [Leather, Cloth, Armor](https://opengameart.org/content/footsteps-leather-cloth-armor)

Fonts: Cinzel and Alegreya Sans, SIL Open Font License 1.1 (licence texts in `game/ui/kit/fonts/`).


## Generated

| IDs | Generator | Notes |
|---|---|---|
| H-U01 H-U02 H-U03 H-U05 | `assets_src/units/human.py` | Armour, helmets, boots generated; bodies and clothes from the packs above |
| H-U04 H-U06 to H-U11 and their arms | `assets_src/units/human2.py`, `more.py`, `giants.py` (`scripts/more_units.sh`) | Bodies and clothes from the packs above; armour, robes, weapons, horse, elephant and all their animations generated |
| H-U01 to H-U07, their arms, `kit.png`, `kit.json`, `kit_shade.png` | `assets_src/units/kit_human.py`, `assets_src/units/kit/` (`scripts/kit_units.sh human [ids]`, after `units.sh` and `more_units.sh`) | Body, head and face texture from the packs above; clothes, armour and weapons generated; occlusion baked by Cycles. The picture is made from `assets_src/units/sheets/mat_human.png` and `orn_human.png`, both generated with Gemini for this project |
| E-U01 to E-U10, E-U12 to E-U17, their arms, `kit.png`, `kit.json`, `kit_shade.png` | `assets_src/units/kit_elf.py`, `assets_src/units/kit/` (`scripts/kit_units.sh elf [ids]`, after `races.sh elf`) | Base body and movements from the packs above; clothes, armour, weapons, masks, crowns and the eagle generated; the owl and bear heads from `kit/heads` (painted by code); the tree man, the bear and the horses keep their bodies; the queen's head is the hero's, copied from `beasts.png` into `kit.png`; occlusion baked by Cycles. The picture is made from `assets_src/units/sheets/mat_elf.png` and `orn_elf.png`, both generated with Gemini for this project |
| N-U01 to N-U10, N-U12 to N-U17, N-U01b and N-U13r on the kit, their arms, `necropolis/units/kit*` | `assets_src/units/kit_necropolis.py`, `kit/necropolis_*.py` (`scripts/kit_units.sh necropolis`) | Bones, armour, cloth and weapons generated; occlusion baked by Cycles; picture from `assets_src/units/sheets/{mat,orn}_necropolis.png`, made with Gemini for this project; Dracula's face and hair from the hero painting (`beasts.png`) |
| E-U04 E-U06 to E-U10, their arms | `assets_src/units/elf2.py`, `necropolis2.py`, `more.py`, `giants.py` (`scripts/races.sh`) | Dendroid, bear man and unicorn generated; elf bodies and hair from the packs above |
| E-U11 and its rig | `assets_src/units/kit/elf_beast.py` on the skeleton of `giants.py` (`scripts/kit_units.sh elf E-U11`); head from `kit/heads` | Gigantic Bear with the wood round its deck; deck, clips and legs as before |
| N-U11 and its rig | `assets_src/units/kit/necropolis_beast.py` on the skeleton of `giants.py` (`scripts/kit_units.sh necropolis N-U11`) | Black Widow with the chapel; deck, clips and legs as before |
| H-U17, E-U17, N-U17 (pikemen), their arms, W15 and W16 | `assets_src/units/pikemen.py` (built by `scripts/more_units.sh`, `scripts/races.sh`) | Armour, shields and pikes generated after concept pictures made with Gemini; bodies, hair and animations from the packs above; levels 1 and 2 made by `common.auto_level` |
| E-U01 E-U02 E-U03 E-U05 | `assets_src/units/` (`scripts/races.sh`) | Elf bodies, hair and part of the clothes from the packs above; skeletons, armour, leaves, ears and textures generated |
| Proportions, stance, gait and own clips of every unit; robes of the lich, the ghost and Dracula; baked shade | `assets_src/base/forms.py` | One row of numbers per unit (`FORMS`). The mesh and its bones are stretched together, then all 16 clips are made again for that body. `COLOR.r` = shade, `COLOR.g` = worn edges, `COLOR.b` = height in a flame |
| H-U12 King, E-U12 Elf Queen, N-U12 Dracula | `assets_src/units/heroes.py`, their cloth, plate and faces painted by `hero_paint.py` and `hero_face.py` (last row of `beasts.png`), shade of the near model baked by Cycles into `hero_shade.png` | Own models, no asset copied; hands of the queen and of Dracula from the packs above |
| `game/assets/shared/cues.json` | `assets_src/audio/cues.py` | Beat, first strong place and loudness curve of each piece, measured |
| H-U11-rig E-U11-rig N-U11-rig | `giants.py`, `more.py` | Beasts with real bones; their legs are described in `rig` of meta.json |
| E-W, N-W 01 02 03 05 06 07 | `assets_src/units/` | Weapons and shields |
| H-B 01 to 19, X-S01 to X-S04 | `assets_src/buildings/` (`scripts/buildings.sh`) | Human castle pieces and siege engines with their textures; no third-party parts |
| H-S 01 to 03, E-S 01 to 03, N-S 01 to 03 | `assets_src/buildings/machines.py` (`scripts/machines.sh`) | War machines of each race (catapult, trebuchet, ram) with their own textures and poses, all generated: Lion Catapult, Royal Trebuchet, Golden Ram; Bending Willow, Rooted Giant, Stag Ram; Grave Hurler, Tower of Bones, Horned Hearse. X-S01 to X-S03 are the fallback |
| E-B 01 02 04 to 08 11 12 18 20 21 22 | `assets_src/buildings/cities.py` | Elf city: spike wall, gate, lookouts, wooden houses, giant trees (foliage from X-P01 and X-P02), hanging bridge, stairs round trunks |
| N-B 01 02 04 to 08 11 to 14 16 17 18 21 | `assets_src/buildings/cities.py` | Necropolis: dark wall, thorn towers, vampire's castle, arched bridge, tombs, graves, dead trees |
| Other E-B and N-B numbers | older set | No longer used by the game |
| Terrain, sky, water, grass, camps, weather | `native/src/land/`, `game/world/`, `game/shaders/` | Made by code |
| `game/assets/<people>/arms/` | `assets_src/units/first_person.py` (`scripts/first_person.sh`) | Close-up arms, weapons and shields made from the unit models above |
| Interface frames, buttons, portraits, menu pictures | `assets_src/ui/` | Rendered in Blender from the game's own models and finished with `tools/art` |
| H-W01 to H-W07, X-W01, X-P00 | `assets_src/base/shapes.py` | Weapons, shields, flag |
| Unit cards, `game/ui/art/skins/*/unit_*.jpg` | `scripts/unit_cards.sh [race] [ids\|all]` | Rendered in Blender from the game's own models, no paintings; without ids only cards older than their model; new races are found by themselves |
| Bow, crossbow, spear and shield-run clips | `assets_src/base/rig.py` | Inverse kinematics on library clips |
| H-T10 to H-T18, E-T10 to E-T18, N-T10 to N-T18, X-T10 | `assets_src/audio/build_music.py` (scores: `music_*.py` and the LMMS projects; moods and keys: `MUSIC.md`); instruments fetched by `scripts/fetch_orchestra.py` | Own compositions, played on recorded instruments of [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) (CC0); choir made from its string recordings, quiet pads by LMMS. All at -16 LUFS |
| H-T01, H-T08, E-T01, N-T01, X-F20 to X-F22 | `assets_src/audio/build_audio.py` | Synthesised music, horn, flag, click. All music is at -16 LUFS |
| X-F01 to X-F19, X-F23 to X-F72 | `assets_src/audio/build_effects.py` | Combat effects: layers of the CC0 recordings below, 5 variants each, equal loudness |
| H-V<unit><1 man, 2 woman><nn> | `scripts/voices.sh` | Lines 01-19 (and women's deaths and war cries) by Qwen3-TTS VoiceDesign (Apache-2.0) from written descriptions in `assets_src/audio/cast.py`; no real person is imitated. Other shouts are cut from the CC0 recordings below. Qwen takes are picked with Whisper and the Chatterbox voice encoder (both MIT) |
| Pictures in `docs/media`, trailers and posters of the releases | `scripts/film.sh` | Filmed in the game itself; own music; the narrator is made with Qwen3-TTS VoiceDesign (Apache-2.0) from a written description, no real person |
