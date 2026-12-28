---
schema_version: 1
id: K-73fbc034
type: knowledge
title: Cloud shadows need a custom light() in every lit shader
author: Nazar Pasichnyk
tags:
- light-and-dark
created: "2026-12-28T13:54:56.614661+02:00"
updated: "2026-12-28T13:54:56.614661+02:00"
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
Godot has no cookie for a directional light, so shaders/cloud.gdshaderinc replaces light() and dims only LIGHT_IS_DIRECTIONAL. New lit shaders: include it, set cloud in vertex(), call LIT() in fragment(). light() cannot see SPECULAR, RIM, BACKLIGHT.

## Log
- 2026-12-28T13:54:56.614798+02:00 [created] Cloud shadows need a custom light() in every lit shader
