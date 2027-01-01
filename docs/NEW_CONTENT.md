# New content, the short way

`data/units/*.toml` is the one source of every unit: battle numbers, names for each people, text on the army page,
group, shares, voice and stand-in model. `scripts/units.py` checks them and writes `native/src/sim/unit_table.rs`
and `game/units/unit_data.gd` (never edit those two). `scripts/units.py --check` says whether they are current,
`scripts/units.py --same COMMIT` whether the battle numbers are still those of a commit.

## Change a unit
Edit its file, then `scripts/units.py && ./build.sh`. The numbers are before the factors of each people.

## New unit
    scripts/new_unit.sh human U18 "Halberdier" --from U02
    ./build.sh
    timeout 100 tools/godot/godot --headless --audio-driver Dummy --path game --import
It is on the army page and fights, with the model, cards and sounds of its source. All three peoples get it.
Sources: U01 to U10 and U17 (heroes, giants, flyers, folk and summoners live by their number).
Own model, built from `assets_src/units/stubs/H-U18.py`:
    scripts/kit_units.sh human H-U18 && scripts/first_person.sh && scripts/unit_cards.sh human
    timeout 100 tools/godot/godot --headless --audio-driver Dummy --path game --import   # or the battle has no model for it
Riders and giants keep the mesh of their source: give those a function of their own in `kit_<people>.py`.
Old saves cannot be loaded after a unit is added. At most 32 kinds.

## New battlefield object or building
    scripts/new_object.sh H-B40 "Guild house" --from H-B25     # a building piece
    scripts/new_object.sh X-P30 "Old oak" --from X-P01         # a prop
It is a model at once (copied) and the builders keep it through `assets_src/objects.json`.
Placing it in battles is by hand: castle layouts in `native/src/land/castle/`, scatter in `game/world/world_view.gd`.

## New people
    scripts/new_race.sh Dwarf --from human
Writes its names into every unit file, `data/races.toml` (with `off = true`, so the game does not offer it yet)
and `data/missing/dwarf.txt` (models to make), and prints the places of the code that name the three peoples.
The game is not yet ready for a fourth people by itself: factors, magic, menus, sounds and castles are by hand.

All three scripts were proven on 2027-01-01: a unit fought in a played battle with its source's model and with its own,
and a building, a prop and a people were made without errors.
