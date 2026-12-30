---
schema_version: 1
id: K-9598bd5c
type: knowledge
title: "Film camera: recipes and traps for trailers, posters and pictures"
author: Nazar Pasichnyk
tags:
- rendering
- tooling
created: "2026-12-30T03:15:57.558929+02:00"
updated: "2026-12-30T14:35:31.862909+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: "round 14 filming, 2026-12-30; scripts/film.sh, game/tests/film.gd"
last_verified: null
supersedes: []
---

## Description
scripts/film.sh <shot.json> <out> films a scripted real battle; fields are listed at the top of game/tests/film.gd. Traps: 'do' events run only from second 0, so let a clash run 5-6 s and cut the beginning off; still pictures are capped by the screen (about 1920x944) while movies are true 1920x1080; two film runs may go side by side. Good views come from scouting: one run with 8-10 stills from different places, then film only the best. Best places: L09 with 4000 men, W16, 17:30 at flag0 (thousands and spiders); L03 M05 18:00 at castle0 (red castle) and flag0 (elephant). L06 is pretty but empty. Giants' legs often block a low camera.

## Log
- 2026-12-30T03:15:57.602416+02:00 [created] Film camera: recipes and traps for trailers, posters and pictures
- 2026-12-30T14:35:31.862987+02:00 [note] Second round, 2026-12-30: heroes and units face the camera only when they are spawned FIRST, a host of enemies follows behind the camera (95 m) and time runs slowly ([0,'slow',.04]). Good first-person shots come from L09 at flag0 with 'clash' .7 and 'put' -14,1,16; the forest map L01 is too crowded. The flying player is unit U14, not the hero U12. 'lamps' of a shot light a face. A QR code needs 12 points a square on a 2400x3200 poster to survive Telegram (960x1280). A shell loop waiting with pgrep -f for its own words never ends.
