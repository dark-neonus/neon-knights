---
schema_version: 1
id: K-27cbbc11
type: knowledge
title: First-person weapons are cut from the kit parts of the unit
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-28T16:14:28.686025+02:00"
updated: "2026-12-28T16:14:28.686025+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: built and photographed with hands_test, 2026-12-28
last_verified: null
supersedes: []
---

## Description
assets_src/units/first_person_kit.py (table GEAR) takes the free parts on hand/forearm bones of a kit unit back into the grip frame, adds bevel, cord grip, plank shield backs; output game/assets/<people>/arms/<R>-Wxx.glb. Pikemen poses are stubbed out there. Staffs, W13, W14 are still the old models. Rerun scripts/first_person.sh after a kit weapon changes.

## Log
- 2026-12-28T16:14:28.686118+02:00 [created] First-person weapons are cut from the kit parts of the unit
