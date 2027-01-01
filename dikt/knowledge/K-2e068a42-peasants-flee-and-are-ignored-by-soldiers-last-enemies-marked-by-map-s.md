---
schema_version: 1
id: K-2e068a42
type: knowledge
title: "Peasants flee and are ignored by soldiers; last enemies marked by map size"
author: Nazar Pasichnyk
tags:
- simulation
created: "2027-01-02T01:41:42.105946+02:00"
updated: "2027-01-02T01:41:42.105946+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: native/src/sim/exodus.rs, tests of 2 January 2027
last_verified: null
supersedes: []
---

## Description
Peasants and women are left out of the coarse grid, so soldiers never seek them unless they strike. They run to the map edge when their side has 30 % or less of its greatest strength and the enemy twice as many men; no reward or penalty. Last enemies are shown from 100 men on a 3072 m land (by area, at most a quarter of the first strength, at least 10), in groups linked at 30 m. Before, 108 peasants per side were shown as enemies in the steppe battle while the last 15 soldiers stood 900 m away.

## Log
- 2027-01-02T01:41:42.106061+02:00 [created] Peasants flee and are ignored by soldiers; last enemies marked by map size
