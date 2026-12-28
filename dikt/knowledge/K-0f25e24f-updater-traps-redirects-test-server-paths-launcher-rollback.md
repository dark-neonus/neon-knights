---
schema_version: 1
id: K-0f25e24f
type: knowledge
title: "Updater traps: redirects, test server paths, launcher rollback"
author: Nazar Pasichnyk
tags:
- build
created: "2026-12-28T14:48:31.297179+02:00"
updated: "2026-12-28T14:48:31.297179+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: scripts/update_test.sh, 2026-12-28
last_verified: null
supersedes: []
---

## Description
HTTPRequest with max_redirects=0 gives the 302 and Location, so each hop can be checked for HTTPS. In test mode every URL, redirects too, must start with update-url. The launcher rolls back a version that never proves itself (menu up 1 s), so headless checks of a fresh update need --fixed-fps 60 --quit-after 400.

## Log
- 2026-12-28T14:48:31.297223+02:00 [created] Updater traps: redirects, test server paths, launcher rollback
