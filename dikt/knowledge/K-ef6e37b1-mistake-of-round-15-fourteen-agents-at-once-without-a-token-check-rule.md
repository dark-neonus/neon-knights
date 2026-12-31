---
schema_version: 1
id: K-ef6e37b1
type: knowledge
title: "Mistake of round 15: fourteen agents at once without a token check; rules for the next time"
author: Nazar Pasichnyk
tags:
- agents
- tooling
created: "2026-12-31T21:09:45.893545+02:00"
updated: "2026-12-31T21:09:45.893545+02:00"
links:
  jira: []
  mr: []
  commits: []
  confluence: []
  items: []
status: active
source: own mistake, usage history of 2026-12-31
last_verified: null
supersedes: []
---

## Description
31 Dec 2026, 45 wishes. I started 11 Sonnet agents without reading the session limit, resumed all 11 after a restart and added 3 more, then told the player I could not see the usage, though usage.py had been used three days before. The player had to ask. Session: 6 % at the start, 29 % after 16 minutes, about 45 % two minutes after the restart, 50 % at 21:05. Three agents had to be paused half done and every deadline cut by 20 minutes. Conclusions: (1) search dikt for limits and read the usage before starting agents, see 'How to read the session and week token limit'. (2) Plan by tokens as well as time: starting or resuming is the dear part, running is about 1 % a minute for 11 agents. (3) Start 5 to 6 agents, the most wanted items first; start the next when one is done. (4) Restart the computer or settle known trouble (driver, updates) BEFORE starting agents, since each restart is paid by every agent again. (5) What a script can do (building models, rendering previews, tests) the main session runs by itself. (6) Keep 15 % for merging and testing. (7) Tell the player the expected cost before starting, not after.

## Log
- 2026-12-31T21:09:45.893650+02:00 [created] Mistake of round 15: fourteen agents at once without a token check; rules for the next time
