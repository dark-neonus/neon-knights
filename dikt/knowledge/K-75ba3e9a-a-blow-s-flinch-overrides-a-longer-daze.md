---
schema_version: 1
id: K-75ba3e9a
type: knowledge
title: A blow's flinch overrides a longer daze
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-28T13:52:28.746176+02:00"
updated: "2026-12-28T13:52:28.746176+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: riders_break test, 2026-12-28
last_verified: null
supersedes: []
---

## Description
hurt() sets stun to the flinch time, so a pike's 1.3 s daze set just before was cut to 0.6 s; Act::Speared now restores it. Set long stuns after hurt, not before.

## Log
- 2026-12-28T13:52:28.746280+02:00 [created] A blow's flinch overrides a longer daze
