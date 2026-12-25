# Asset register

Every third-party or generated asset must be listed here before it is used. ID rules: SPEC section 14. Per-asset name, source and triangles: `game/assets/*/meta.json`, shown in the viewer (`./viewer.sh`).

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

Voices: [Male Grunt/Yelling sounds](https://opengameart.org/content/male-gruntyelling-sounds) from OpenGameArt, licence CC0 (also offered as OGA-BY 3.0). Raw files belong in `assets_src/packs/oga-male-grunts/x/`.

Tools shipped in the repository: three.js r188 (MIT, `viewer/vendor/`), used by the viewer only.

## Generated

| IDs | Generator | Notes |
|---|---|---|
| H-U01 H-U02 H-U03 H-U05 | `assets_src/build_units.py` | Armour, helmets, boots generated; bodies and clothes from the packs above |
| H-W01 to H-W07, X-W01, X-P00 | `assets_src/shapes.py` | Weapons, shields, flag |
| Bow, crossbow, spear and shield-run clips | `assets_src/rig.py` | Inverse kinematics on library clips |
| H-T, X-T, X-F | `assets_src/build_audio.py` | Synthesised music and effects |
| H-V01 to H-V10, H-V41 to H-V50 | `scripts/voices.sh spoken` | Spoken lines. Acted by Chatterbox (MIT) in voices made by Kokoro (Apache-2.0); no real person is imitated. Chatterbox adds an inaudible watermark |
| H-V11 to H-V40 | `scripts/voices.sh recorded` | Death, war cry, hurt, attack: cut from the recordings below |
