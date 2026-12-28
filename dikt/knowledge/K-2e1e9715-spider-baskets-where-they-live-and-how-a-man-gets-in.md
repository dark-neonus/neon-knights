---
schema_version: 1
id: K-2e1e9715
type: knowledge
title: "Spider baskets: where they live and how a man gets in"
author: Nazar Pasichnyk
tags:
- units
created: "2026-12-28T14:01:27.877516+02:00"
updated: "2026-12-28T14:01:27.877516+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: code of branch r12/baskets, 2026-12-28
last_verified: null
supersedes: []
---

## Description
Positions in one place: Widow.basket in assets_src/units/giants.py (x mirrored, z, floor, half width; model units, 1 unit = 15 m on the field) -> meta.json -> sim.set_basket. Model: kit/basket.py, reusable for elephant and bear. Unit.rung encodes it: |rung| 2..3 down, 3 in basket, 4..5 up, sign = side. Jump at a side edge of the deck goes down, jump climbs back, crouch or E drops to ground. Only weapons with range >= 2.5 reach a man in it (LONG_REACH, sim/mod.rs level()).

## Log
- 2026-12-28T14:01:27.877596+02:00 [created] Spider baskets: where they live and how a man gets in
