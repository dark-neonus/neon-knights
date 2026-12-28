---
schema_version: 1
id: K-8d60862a
type: knowledge
title: "Self-balancing: scripts/balance.py over headless battles, numbers in sim/dials.rs"
author: Nazar Pasichnyk
tags:
- balance
created: "2026-12-28T14:11:05.820818+02:00"
updated: "2026-12-28T14:11:05.820818+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: built and checked, 2026-12-28
last_verified: null
supersedes: []
---

## Description
tools: native/examples/arena.rs (JSON jobs in, results out), native/src/sim/dials.rs (table, env NK_DIALS JSON, defaults identical to old code in 2 seeded battles), scripts/balance.py measure/tune/compare/apply, scripts/balance.toml, docs/BALANCE.md. Branch r12/tune. Found numbers are never applied automatically.

## Log
- 2026-12-28T14:11:05.820916+02:00 [created] Self-balancing: scripts/balance.py over headless battles, numbers in sim/dials.rs
