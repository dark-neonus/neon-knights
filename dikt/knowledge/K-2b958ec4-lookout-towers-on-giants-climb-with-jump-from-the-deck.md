---
schema_version: 1
id: K-2b958ec4
type: knowledge
title: "Lookout towers on giants: climb with jump from the deck"
author: Nazar Pasichnyk
tags:
- units
- spider
- controls
- siege
created: "2026-12-28T13:31:23.981053+02:00"
updated: "2026-12-28T13:31:23.981053+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: siege.rs and commits of 2026-12-28
last_verified: null
supersedes: []
---

## Description
Each giant has a lookout with a ladder; see over rail and legs, shoot and steer from there. Jump takes one up and down (tower_key(u, input.jump, input.jump || input.crouch) fixed climbing down). A bot bowman keeps watch when the player does not.

## Log
- 2026-12-28T13:31:23.981090+02:00 [created] Lookout towers on giants: climb with jump from the deck
