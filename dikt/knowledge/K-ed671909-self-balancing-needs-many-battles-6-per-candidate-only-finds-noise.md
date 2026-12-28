---
schema_version: 1
id: K-ed671909
type: knowledge
title: "Self-balancing needs many battles: 6 per candidate only finds noise"
author: Nazar Pasichnyk
tags:
- balance
created: "2026-12-28T14:23:57.267768+02:00"
updated: "2026-12-28T14:23:57.267768+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: scripts/balance.py tune and compare, 2026-12-28
last_verified: null
supersedes: []
---

## Description
Demo: siege.* dials, 40 men, 1 generation of 8x6: on tuning seeds best loss 0.026 against 0.074 for defaults, on 12 fresh seeds 0.132 against 0.097 (se 0.06): no real gain. Attackers' win share of the same defaults ranged 0.33 to 0.53 between seed sets. Use 48+ battles per candidate, hours, and judge only with compare.

## Log
- 2026-12-28T14:23:57.267873+02:00 [created] Self-balancing needs many battles: 6 per candidate only finds noise
