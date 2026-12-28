---
schema_version: 1
id: K-15d85ed6
type: knowledge
title: "Two agents own the same picture or meta file: merge both sides by hand"
author: Nazar Pasichnyk
tags:
- git
- agents
- build
created: "2026-12-28T13:31:24.224205+02:00"
updated: "2026-12-28T13:31:24.224205+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: merge commits of 2026-12-27/28
last_verified: null
supersedes: []
---

## Description
Frequent conflicts: docs/ASSETS.md rows, assets_src/units/common.py, game/assets/*/units/meta.json, lib.rs. Keep both entries, update triangle counts, rebuild, import, then quick check.

## Log
- 2026-12-28T13:31:24.224243+02:00 [created] Two agents own the same picture or meta file: merge both sides by hand
