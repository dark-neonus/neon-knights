---
schema_version: 1
id: K-4df1810f
type: knowledge
title: "Trap: aloft() decides what counts as flying form"
author: Nazar Pasichnyk
tags:
- flight
- simulation
created: "2026-12-28T13:39:00.612953+02:00"
updated: "2026-12-28T13:39:00.612953+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: code, 2026-12-28
last_verified: null
supersedes: []
---

## Description
A flyer-kind player on foot and a grounded bot flyer are not aloft (flyers.rs). soar() now keeps shove, so throws move winged heroes; it used to zero it.

## Log
- 2026-12-28T13:39:00.613053+02:00 [created] Trap: aloft() decides what counts as flying form
