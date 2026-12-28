---
schema_version: 1
id: K-e53082bd
type: knowledge
title: Shader names that clash with cloud.gdshaderinc
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-28T13:54:56.825468+02:00"
updated: "2026-12-28T13:54:56.825468+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: r12/sky work, 2026-12-28
last_verified: null
supersedes: []
---

## Description
A uniform called light breaks compiling ('Redefinition of light'); world_props foliage colour is now pale. Terrain includes it by relative path because the cave variant rewrites include paths.

## Log
- 2026-12-28T13:54:56.825569+02:00 [created] Shader names that clash with cloud.gdshaderinc
