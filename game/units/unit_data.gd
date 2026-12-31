class_name UnitData
## Written by scripts/units.py from data/units/*.toml and data/races.toml. Do not edit.

const COUNT := 21
## Race -> [folder, first letter of its IDs], in the order of the race numbers of the simulation.
const RACES := {"human": ["human", "H"], "elf": ["elf", "E"], "necropolis": ["necropolis", "N"]}
const IDS := ["U01", "U02", "U03", "U04", "U05", "U06", "U07", "U08", "U09", "U10", "U11", "U12", "U13", "U14", "U15", "U16", "U17", "U17", "U19", "U20", "U21"]
const LIKE := [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
const STAND_IN := ["U01", "U02", "U03", "U03", "U05", "U05", "U05", "U05", "U03", "U03", "U05", "U12", "U12", "U01", "U01", "U01", "U13", "U02", "U15", "U15", "U15"]
const ARMS := ["U01", "U02", "U03", "U03", "U05", "U05", "U05", "U05", "U03", "U03", "U05", "U12", "U13", "U13", "U15", "U16", "U01", "U01", "U01", "U01", "U01"]
const SOUND := ["H-U01", "H-U02", "H-U03", "H-U03", "H-U05", "H-U05", "H-U05", "H-U05", "H-U03", "H-U03", "H-U05", "H-U05", "H-U05", "H-U05", "H-U01", "H-U01", "H-U05", "H-U05", "H-U09", "H-U01", "H-U01"]
const MIX := [0.28, 0.11, 0.16, 0.08, 0.1, 0.05, 0.03, 0.07, 0.025, 0.02, 0.002, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.07, 0.015, 0.0, 0.0]
const ARMY_MIX := [0.222, 0.095, 0.14, 0.07, 0.09, 0.045, 0.03, 0.06, 0.025, 0.02, 0.002, 0.0, 0.028, 0.01, 0.035, 0.035, 0.0, 0.065, 0.015, 0.0, 0.0]
const ARMY := [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 17, 18]
const PLAYABLE := {"U01": 0, "U02": 1, "U03": 2, "U04": 3, "U05": 4, "U06": 5, "U07": 6, "U08": 7, "U09": 8, "U10": 9, "U11": 10, "U12": 11, "U14": 13, "U15": 14, "U16": 15, "U17": 17, "U19": 18}
const ABOUT := {"U01": "Quick and even in all things. Strikes once a second.", "U02": "Long reach and a shield. Keeps riders away.", "U03": "Hold to draw. Arrows fall in an arc up to 80 m.", "U04": "Flat bolts that pierce armour. Slow to load.", "U05": "Heavy armour, hard blows, slow feet.", "U06": "A great blade that cuts through three men.", "U07": "Huge. The hammer shakes the ground.", "U08": "Gathers speed slowly and turns wide. At full gallop rides men down. Good in the open, poor among trees.", "U09": "Balls of fire that burst and burn.", "U10": "Holds enemies fast, and slows those further off.", "U11": "You ride a beast of your own. C takes the reins. Costs eight men of the reserve.", "U12": "Only you can be the hero. 1 sword, 2 bow, 4 hammer with shockwave, 5 fireball.", "U14": "Jump to fly. A blow in the air is a dash that throws them back; aimed down, it strikes the ground. Shots hurt twice as much aloft, and your blows from there half.", "U15": "1 bare fists, 2 a hoe. Weak and poor, but quick on the feet.", "U16": "1 bare fists, 2 a hoe. Weak and poor, but quick on the feet.", "U17": "A long pike and a shield as tall as a man. Stops riders from the front. Slow, and weak from the side.", "U19": "Calls weak, fast fighters and throwers to fight for him. Keeps behind the line."}
const GROUPS := [["People", [15, 14]], ["Foot", [0, 1, 17, 4, 12, 5]], ["Bows and crossbows", [2, 3]], ["Mages", [9, 8, 18]], ["Riders and flyers", [7, 13]], ["Giants", [6, 10]], ["Hero", [11]]]
const NAMES := {
	"H": ["Swordsman", "Legionary", "Archer", "Crossbowman", "Knight", "Heavy Knight", "Paladin", "Horseman", "Fire Mage", "Ice Mage", "War Elephant", "King", "Captain", "Angel Knight", "Peasant", "Peasant Woman", "Captain on his horse", "Pikeman", "Priest", "Believer", "Stone Thrower"],
	"E": ["Blade Dancer", "Thorn Guard", "Elven Archer", "Ranger", "Golden Knight", "Dendroid", "Great Bear", "Unicorn Knight", "Sun Druid", "Dryad", "Gigantic Bear", "Elf Queen", "Warden", "Eagle Rider", "Elf", "Elf Woman", "Warden on a white horse", "Glaive Guard", "Beast Druid", "Wolf", "Gnome"],
	"N": ["Skeleton", "Bone Spearman", "Skeleton Archer", "Bone Crossbowman", "Grave Knight", "Dread Guard", "Abomination", "Black Knight", "Lich", "Ghost", "Black Widow", "Dracula", "Captain of the Dead", "Vampire", "Skeleton", "Ghost of the Town", "Captain of the Dead on his horse", "Bone Pikeman", "Necromancer", "Small Spider", "Bone Thrower"],
}
