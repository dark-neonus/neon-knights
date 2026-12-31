---
schema_version: 1
id: K-8630458b
type: knowledge
title: "Running the commander duel: sim::brain_duel::duel with DUEL_SET fit, check or third"
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-31T22:13:48.486141+02:00"
updated: "2026-12-31T22:13:48.486141+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: runs of 31 Dec 2026
last_verified: null
supersedes: []
---

## Description
scripts/rust_tests.sh -- sim::brain_duel::duel --exact --ignored --nocapture; 24 battles, 4 threads; took 14 min wall at load 60, so measure when the machine is free. L01 and L02 battles end at about 200 s with both armies nearly destroyed, so kills matter more there than flags. check and third sets are unused for tuning so far.

## Log
- 2026-12-31T22:13:48.486258+02:00 [created] Running the commander duel: sim::brain_duel::duel with DUEL_SET fit, check or third
