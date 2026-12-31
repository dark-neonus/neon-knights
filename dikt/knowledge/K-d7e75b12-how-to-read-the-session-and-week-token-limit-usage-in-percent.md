---
schema_version: 1
id: K-d7e75b12
type: knowledge
title: How to read the session and week token limit (usage in percent)
author: Nazar Pasichnyk
tags:
- agents
- tooling
created: "2026-12-31T21:06:50.283324+02:00"
updated: "2026-12-31T21:06:50.283324+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: script run and history read, 2026-12-31
last_verified: null
supersedes: []
---

## Description
Run python3 Context.local/handover/usage.py (local, not in git). It prints the share used of the five-hour session and of the seven-day week, with the time of the reading. Source: ~/.config/Code/User/globalStorage/growthjack.claude-code-usage/quota-observations-v2.json, written by the VS Code usage extension: observations with provider, periodType (five-hour, seven-day), usedFraction, observedAt (ms since 1970) and resetAt (s since 1970, the reset time). The file keeps history, so the rate per minute can be computed. It may lag by a few minutes; if the time of the reading is old, ask the player for /usage. Measured 31 Dec 2026: 11 Sonnet agents used about 1 % of a session a minute, more while starting; resuming 11 after a restart and starting 3 more cost about 15 % at once, because all is read again. Check before starting agents and every 10 minutes; keep 15 % for merging.

## Log
- 2026-12-31T21:06:50.283449+02:00 [created] How to read the session and week token limit (usage in percent)
