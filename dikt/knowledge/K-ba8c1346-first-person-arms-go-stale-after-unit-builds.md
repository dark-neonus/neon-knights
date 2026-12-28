---
schema_version: 1
id: K-ba8c1346
type: knowledge
title: First-person arms go stale after unit builds
author: Nazar Pasichnyk
tags:
- units
created: "2026-12-28T14:00:48.886137+02:00"
updated: "2026-12-28T14:00:48.886137+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: file sizes after rebuild, 2026-12-28
last_verified: null
supersedes: []
---

## Description
scripts/kit_units.sh does not refresh game/assets/*/arms; run scripts/first_person.sh after it. Seven arm files still showed old units on 2026-12-28.

## Log
- 2026-12-28T14:00:48.886224+02:00 [created] First-person arms go stale after unit builds
