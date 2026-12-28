---
schema_version: 1
id: K-d004b181
type: knowledge
title: "Plain cargo fails here: run Rust tests through scripts/rust_tests.sh"
author: Nazar Pasichnyk
tags:
- build
- testing
created: "2026-12-28T13:30:43.415049+02:00"
updated: "2026-12-28T13:30:43.415049+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: docs/DEVELOPMENT.md, 2026-12-28
last_verified: null
supersedes: []
---

## Description
The toolchain is pinned through mise (Rust 1.99.0, profile quick). Full suite takes about 6 to 8 minutes and uses all threads: never beside builds or speed measurements. Filter by name words.

## Log
- 2026-12-28T13:30:43.415085+02:00 [created] Plain cargo fails here: run Rust tests through scripts/rust_tests.sh
