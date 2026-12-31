---
schema_version: 1
id: K-93281a01
type: knowledge
title: Windows DLL is cross-built with Zig as linker
author: Nazar Pasichnyk
tags:
- combat
created: "2026-12-31T22:18:52.757384+02:00"
updated: "2026-12-31T22:18:52.757384+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: built and ran in Wine 10, 2026-12-31
last_verified: null
supersedes: []
---

## Description
scripts/build_windows.sh + zig_windows.sh build nk_native.dll for x86_64-pc-windows-gnu; drop -lmsvcrt -lmingwex -lmingw32 -nodefaultlibs and pass list.def bare. Never run release.sh or build.sh with XDG_DATA_HOME set: it rebuilds all crates (about 12 minutes).

## Log
- 2026-12-31T22:18:52.757488+02:00 [created] Windows DLL is cross-built with Zig as linker
