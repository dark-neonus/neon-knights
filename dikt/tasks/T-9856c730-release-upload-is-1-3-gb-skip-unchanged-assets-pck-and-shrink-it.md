---
schema_version: 1
id: T-9856c730
type: task
title: "Release upload is 1.3 GB: skip unchanged assets.pck and shrink it"
author: Nazar Pasichnyk
tags:
- build
created: "2026-12-28T14:48:31.377565+02:00"
updated: "2026-12-28T15:00:34.890156+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: done
priority: 3
due: null
checklist: []
---

## Description
Each --publish uploads the full archive (544 MB), assets.pck (600 MB) and engine (133 MB) even if unchanged. latest.json could name an earlier release's asset (the updater then takes URLs from that tag, still this repository only).

## Outcome
release.sh uploads only parts whose sha256 changed; latest.json points at the earlier release for the rest. Full archive only with x.y.0 or --full.

## Log
- 2026-12-28T14:48:31.377612+02:00 [created] Release upload is 1.3 GB: skip unchanged assets.pck and shrink it
- 2026-12-28T15:00:34.890234+02:00 [closed] release.sh uploads only parts whose sha256 changed; latest.json points at the earlier release for the rest. Full archive only with x.y.0 or --full.
