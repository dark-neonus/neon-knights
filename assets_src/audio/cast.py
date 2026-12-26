"""Who speaks and what they say. Elves are 1000 + number, the dead 2000 + number. Voice IDs: <race>-V<unit><1 man, 2 woman><nn>; nn 01-19 lines, 21+ hurt, 31+ attack, 41+ death, 51+ war cry."""

NAMES = {1: "Swordsman", 2: "Spearman", 3: "Archer", 5: "Knight", 101: "Elf", 105: "Tree knight", 201: "Risen", 205: "Dread knight"}
# Elves and the dead share one man and one woman between swordsman, spearman and archer.
SPEAKS_FOR = {101: ["E-U01", "E-U02", "E-U03"], 105: ["E-U05"], 201: ["N-U01", "N-U02", "N-U03"], 205: ["N-U05"]}
CAST = {
    11: "A man in his thirties, an ordinary common soldier. Average mid-range male voice, plain and honest, slightly rough. British accent.",
    12: "A woman in her thirties, an ordinary common soldier. Average mid-range adult female voice, plain and down-to-earth, slightly rough. British accent.",
    21: "A man in his forties, a born leader who inspires others. Rich, resonant, noble baritone voice, full of conviction and heart, like a heroic captain in a film. British accent.",
    22: "A woman in her forties, a born leader who inspires others. Rich, resonant, commanding alto voice, full of conviction and heart, like a heroic captain in a film. British accent.",
    31: "A man in his twenties, a nimble, quick-witted archer. Light, agile tenor voice, very fast and crisp speech, sharp and restless. British accent.",
    32: "A woman in her late twenties, a nimble, quick-witted archer. Light, agile adult female voice, very fast and crisp speech, sharp and restless. British accent.",
    51: "A huge man in his fifties, a mighty armoured knight. Extremely deep, strong, booming bass voice, gravelly and slow, full of raw power. British accent.",
    52: "A tall, mighty woman in her forties, an armoured knight. Very deep, strong, husky contralto voice, powerful and stern. British accent.",
    1011: "An ancient elf prince who looks thirty. Clear, silvery, melodious tenor voice, noble, calm and proud, perfect diction, slight Welsh lilt.",
    1012: "An ancient elf huntress who looks thirty. Clear, silvery, melodious mezzo voice, noble and fierce, perfect diction, slight Welsh lilt.",
    1051: "An enormous ancient tree that has learned to speak. Impossibly deep, slow, wooden, creaking bass voice, wise and heavy as a mountain.",
    2011: "A dead man risen from the grave. Dry, hollow, rasping whisper from an empty chest, cold, cruel and hateful, every breath rattles.",
    2012: "The ghost of a dead woman, a banshee. Cold, breathy, wailing voice, rasping and cruel, trembling with hatred, unearthly.",
    2051: "An undead lord in black armour, a demon of war. Monstrously deep, distorted, growling bass voice, slow and merciless, full of dark power.",
}
MOODS = {
    "Greeting": "Warm and friendly, smiling, greeting an old comrade.",
    "Charge": "Roaring a battle cry at the top of the lungs, furious, voice raw from screaming, charging into battle. Extremely loud.",
    "Order": "Shouting an urgent command over the deafening noise of battle. Extremely loud, tense, forceful.",
    "Rage": "Screaming at an enemy in the middle of a fight, blind with rage, snarling, out of breath. Extremely loud.",
    "Fear": "Screaming in sheer terror and panic, voice cracking and trembling, gasping for breath, close to tears. Extremely loud and high-pitched.",
    "Pain": "Crying out in agony, badly wounded, voice breaking, groaning and gasping between the words, desperate.",
    "Victory": "Yelling in wild triumph, overjoyed, laughing with relief, cheering at the top of the lungs.",
}
KINDS = ["Greeting", "Greeting", "Charge", "Order", "Rage", "Fear", "Pain", "Victory"]
LINES = {
    11: ["Well met, friend!", "Still alive, eh? Good man!", "Come on, lads! Charge!", "Hold the line! Hold!", "Get back, you dog!", "There are too many of them!", "Help! Somebody help me!", "We did it! We won!"],
    12: ["Good to see you, friend!", "You're still standing! Good!", "Forward! Get them! Charge!", "Close the gap! Close it, now!", "You'll pay for that!", "No, no, no! They're everywhere!", "I'm bleeding! Help me, please!", "Yes! We beat them!"],
    21: ["Stand tall, my friend. Today is ours.", "I am proud to fight beside you.", "For the king! For our homes! Charge!", "Shields up! Not one step back!", "You will not pass!", "They broke the line! Run! Run!", "I'm hit! Don't stop! Fight on!", "Victory! Raise the banners!"],
    22: ["Lift your head, friend. We stand together.", "I would follow you anywhere.", "With me! For the king! Charge!", "Lock shields! Stand your ground!", "This land is ours! Get out!", "The line is gone! Save yourselves!", "I'm down! Leave me! Fight!", "We stand victorious! Cheer, all of you!"],
    31: ["Hey! Keep your eyes open!", "Quick feet, quick bow. That's me.", "Go, go, go! Now!", "Archers! Loose!", "Got you! Who's next?", "They're coming at us! Move, move!", "My arm! They got my arm!", "Ha! Did you see that shot?"],
    32: ["Hey, you! Don't fall behind!", "I never miss. Well, almost never.", "Go! Run! Go, go!", "Loose! Again! Loose!", "Too slow! You're dead!", "They're right behind me! Help!", "Ah! My leg! I can't run!", "Yes! Straight through the eye!"],
    51: ["Greetings, soldier.", "May your blade never break.", "Crush them all! Charge!", "Stand firm! Let them come!", "I will break you!", "Fall back! We cannot hold them! Fall back!", "Argh! My side! I still stand!", "The field is ours!"],
    52: ["Greetings, soldier.", "Walk behind my shield, friend.", "Break them! For the crown! Charge!", "Hold your ground! Let them come!", "Kneel, or die!", "It's a slaughter! Fall back, now!", "Argh! I'm wounded! Get me up!", "They are broken! The day is ours!"],
    1011: ["The stars shine upon our meeting.", "The forest walks with you, friend.", "For the ancient trees! Strike!", "Bows ready! Let none pass!", "You will never burn this forest!", "They are too many! Into the trees!", "I am struck! The light is fading!", "The forest stands! Victory!"],
    1012: ["Light upon your path, friend.", "Listen. Even the leaves are waiting.", "For the living wood! Attack!", "Loose your arrows! Now!", "Your blood will feed the roots!", "The shadow is upon us! Run!", "It burns! Sister, help me!", "The wood is saved! Sing, sing!"],
    1051: ["Walk softly, little one.", "I was old when your kings were seeds.", "The forest goes to war!", "Stand as the oak stands!", "I will bury you beneath my roots!", "Fire! Fire! Fall back!", "My bark is broken!", "The axes are silent. We have won."],
    2011: ["You smell of the grave, brother.", "Death was only the beginning.", "Rise! Rise and kill them all!", "Close the ranks. Leave none alive.", "Your bones belong to us!", "The light! It burns! Back!", "My bones! They broke my bones!", "All is silent. All is ours."],
    2012: ["I still remember my own funeral.", "So cold. Come closer.", "Tear out their hearts!", "Surround them! Let them scream!", "Join us in the dark!", "No! Not the grave again!", "I am coming apart! Help me!", "Now they are dead, like us!"],
    2051: ["Kneel before me, or walk behind me.", "I have died twice. It bored me.", "Bring me their skulls! Forward!", "Not one step back, or I take your soul!", "I am your end!", "Impossible! Fall back to the crypt!", "You dare wound me?", "Their world is dead. Long live death."],
}
# Wordless shouts made by the voice model, only where no recording fits: women's deaths and war cries.
SHOUTS = {41: ("Death", "Aaaaah! Aargh...", "A long, horrible dying scream of agony that fades into a last breath. No words."), 42: ("Death", "Uuugh... aah...", "Choking, a groan of pain, the last breath leaving the body. No words."),
          51: ("War cry", "Raaaaaaaah!", "A long, savage battle scream at the top of the lungs, full of fury. Extremely loud. No words.")}


MORE = {21: ("Hurt", "Agh!", "A short cry of pain when struck by a blade, less than one second. No words."), 22: ("Hurt", "Ungh!", "A short grunt, hit hard in the stomach, less than one second. No words."),
        31: ("Attack", "Hyah!", "A short fierce shout while striking with a sword, less than one second. No words."), 32: ("Attack", "Hraaa!", "A short savage shout while striking with all strength, less than one second. No words.")}


def vid(c, n):
    return f"{'HEN'[c // 1000]}-V{c % 1000}{n:02d}"


def scripts():
    """id -> (character, kind, text, instruction)"""
    out = {}
    for c, who in CAST.items():
        for i, (kind, text) in enumerate(zip(KINDS, LINES[c])):
            out[vid(c, i + 1)] = (c, kind, text, who + " " + MOODS[kind])
        if c % 10 == 2 or c > 1000:
            for n, (kind, text, how) in {**SHOUTS, **(MORE if c > 1000 else {})}.items():
                out[vid(c, n)] = (c, kind, text, who + " " + how)
    return out
