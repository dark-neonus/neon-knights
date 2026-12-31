---
schema_version: 1
id: K-36806851
type: knowledge
title: Wine set /p cuts the last character of a file with no newline
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-31T22:18:52.944713+02:00"
updated: "2026-12-31T22:18:52.944713+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: Wine smoke test, 2026-12-31
last_verified: null
supersedes: []
---

## Description
launcher.bat reads current with for /f instead. The Windows build runs headless and renders a battle with Vulkan in Wine 10; packed builds hold no tests/, so bot runs need --path game.

## Log
- 2026-12-31T22:18:52.944798+02:00 [created] Wine set /p cuts the last character of a file with no newline
