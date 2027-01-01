# The Ember: draft of a campaign

Draft of 1 January 2027, nothing of it is built. Ten battles, each 10 to 20 minutes, in the lands the game already has.

## The story
The Necropolis hunts for the Ember, the last fire that can wake or burn the dead. You are a common soldier of the human
line who picks it up by accident. At first nobody knows your name; at the end two kings wait for what you decide.

## What carries over
- **Rank.** Soldier, sergeant, captain, champion. Each rank is a right the game already has: to choose your arms, to give a
  group orders, to ride a giant, to use the hero's skills.
- **The company.** Thirty named men. Whoever falls stays dead; who lives through three battles fights better. New men fill
  the gaps, without a name until they have survived one battle.
- **One choice after each battle**, two cards, never more: a new weapon or ten more men, rest or a night march.
- Losing a battle does not end the story. The company shrinks and the next battle starts worse. Only the last one must be won.

## The ten battles
| | Name | Land | What is new in it | How it is won |
|---|---|---|---|---|
| 1 | First Blood | Green Valley, morning | you are one spear in a line of forty | live until the horn; the flag falls anyway |
| 2 | Behind You | The Narrows, rain | retreat, a bridge that can be broken | bring twenty men over, then break the bridge |
| 3 | Night of Torches | Drowned Marsh, no moon | dark, torches, sounds as the only warning | light three fires before the ghouls find you |
| 4 | Riders of the Steppe | Great Steppe, wind | horses; you lead a group for the first time | burn four catapults behind their line |
| 5 | The Old Forest | Old Forest, fog | elves as enemies, ambush from all sides | reach their captain without killing more than ten elves |
| 6 | Hold the Lake | Lake Castle, dusk | defence; the elves come if you spared them | hold the keep until dawn |
| 7 | The Walking Tower | Canyon Castle | a giant breaks walls; climb it | bring it down before the second wall falls |
| 8 | Wings | Mountain Fortress, snow | you fly in with six men | open the gate from inside |
| 9 | The Black Gate | Two Kingdoms, night | all arms at once, you command | take the outer castle |
| 10 | The Last Ember | Two Kingdoms, burning | the vampire king himself | two endings |

**The endings.** Throw the Ember into the castle: the dead fall, and so does everyone you led who was raised on the way.
Or keep it: the war is won at once, and the last picture shows who sits on the black throne now.

## What the game can do already
Lands, weather, hour, both armies and the hero are options of a battle. The simulation can add soldiers at a place (`spawn`),
send a side somewhere (`retarget`), stop reinforcements (`set_reinforce`), set fire (`ignite`), break walls and bridges, and
end a battle with a winner (`end_match`). Messages on the screen and saving in the middle of a battle exist.

## What is missing
1. **A level file with triggers**: "when twenty men are over the bridge, say this, send those". About ten kinds of condition
   and ten of action cover all ten battles.
2. **The company**: names, experience and a saved list between battles.
3. **A page with the road**: the ten places on a map, the company, the two cards.
4. **Goals on the screen** in place of the score, in the plain manner of the present announcements.
5. **Voices or texts** before and after a battle: three or four sentences each, not more.

## Order of work
Build battles 1 to 3 with the level file and plain goals, and no company yet. They show whether fighting for a story is
more fun than fighting for points. If not, stop there: three good missions are still worth having.

## Questions for the player
1. Should fallen men of the company stay dead, or come back wounded after one battle?
2. Is the whole story on the human side, or does each people get its own?
3. Battle 1 is meant to be lost. Is that a strong beginning or an annoying one?
