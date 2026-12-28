---
schema_version: 1
id: K-fb0cc7ef
type: knowledge
title: A new GDScript class or asset needs a headless import, and Variant inference fails to parse
author: Nazar Pasichnyk
tags:
- godot
- build
- testing
created: "2026-12-28T13:30:43.467228+02:00"
updated: "2026-12-28T13:30:43.467228+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: work sessions 2026-12-26..28
last_verified: null
supersedes: []
---

## Description
Run tools/godot/godot --headless --audio-driver Dummy --path game --import and grep ERROR. `var x := <Variant>` (dictionary or array values) is a parse error: give explicit types. "2 resources still in use at exit" is harmless.

## Log
- 2026-12-28T13:30:43.467265+02:00 [created] A new GDScript class or asset needs a headless import, and Variant inference fails to parse
