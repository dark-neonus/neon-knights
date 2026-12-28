---
schema_version: 1
id: K-6b75ca03
type: knowledge
title: In worktrees never use bare git stash, and never commit -a in the main tree
author: Nazar Pasichnyk
tags:
- git
- agents
- tooling
created: "2026-12-28T13:30:43.580310+02:00"
updated: "2026-12-28T13:30:43.580310+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: project rule, 2026-12-26
last_verified: null
supersedes: []
---

## Description
The stash is shared by all worktrees. The player removed README.md on purpose: never restore, add or commit that deletion; add only named files.

## Log
- 2026-12-28T13:30:43.580360+02:00 [created] In worktrees never use bare git stash, and never commit -a in the main tree
