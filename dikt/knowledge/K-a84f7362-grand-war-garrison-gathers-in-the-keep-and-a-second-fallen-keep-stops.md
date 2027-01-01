---
schema_version: 1
id: K-a84f7362
type: knowledge
title: "Grand War: garrison gathers in the keep, and a second fallen keep stops the countdown"
author: Nazar Pasichnyk
tags:
- tactics
- siege
- simulation
created: "2027-01-02T00:56:50.051553+02:00"
updated: "2027-01-02T00:56:50.051553+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: "rule test a_garrison_gathers_in_a_keep_that_is_attacked, march_log MAP=L04 MODE=6 SECONDS=1501 seeds 7 to 9, 2027-01-02"
last_verified: null
supersedes: []
---

## Description
A crowd takes a keep in 8 s, so defenders must be there before: with 25 enemies seen inside the wall all foot in the castle become GARRISON and 4 of 5 get the keep as their post (mind.rs pressed, TO_KEEP, BROKEN_IN), only in mode 6, where a keep falls also while defenders stand in it. 300 v 300 on L04: most defenders in the ring 14 to 18 before, 102 to 108 after; the keep fell after 75 s in 2 of 3 battles before, in none after. Whole wars of bots keep their winners, kills change by at most 2 %. When both keeps have fallen (Match.both) both pools and queues are empty, no countdown, the larger army wins after 480 s (mop.rs). Records (format 2) hold every death and the player's harm by weapon and spell: deeds.rs, Sim::means is set where harm starts.

## Log
- 2027-01-02T00:56:50.051611+02:00 [created] Grand War: garrison gathers in the keep, and a second fallen keep stops the countdown
