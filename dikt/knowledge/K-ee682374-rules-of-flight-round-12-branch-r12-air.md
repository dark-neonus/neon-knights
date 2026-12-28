---
schema_version: 1
id: K-ee682374
type: knowledge
title: Rules of flight (round 12, branch r12/air)
author: Nazar Pasichnyk
tags:
- flight
created: "2026-12-28T13:39:00.296858+02:00"
updated: "2026-12-28T13:39:00.296858+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: code and rule tests in magic.rs, 2026-12-28
last_verified: null
supersedes: []
---

## Description
Dash .95 s, wait 1.5 (DASH, magic.rs); bot dive 1.2/2.85 (DIVE, flyers.rs). Shots on fliers x2 via Sim.shot flag (arrows, engines, lightning); from the air x0.5 on the grounded, in hurt (combat.rs). Dash/dive steeper than 0.6 rad that reaches ground slams 5 m; bot flyer then stands 1.5 s (Unit.rung >0; rung -1 = falling corpse).

## Log
- 2026-12-28T13:39:00.296953+02:00 [created] Rules of flight (round 12, branch r12/air)
