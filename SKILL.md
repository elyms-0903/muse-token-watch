# Token Watch Environment Setup (トークン見張り環境構築)

Set up a zero-token-cost usage watch for a Muse user: a plain script polls the official subscription meter, an agent wakes only when the pace turns abnormal, a dashboard reads files the script writes, and a weekly agent run does the only analysis. Use this skill when the user asks to build, install or rebuild a token or usage watch, or to cut the standing cost of monitoring itself.

## Design principles

- Give every fixed, repeated check to a script or a hook, never to a scheduled agent run. An agent run costs tokens on every tick, including the ticks where nothing changed.

- Let the script keep the previous result and compare only the difference. Wake the agent only when the level changes or a threshold is crossed, and hand it only the changed part.

- Write every reading to files first (a status JSON, a status Markdown and an append-only history JSONL). Build every screen, report and chart to read those files, so opening a dashboard never calls an AI.

- Keep the first run silent. Record the current state as the baseline and notify nobody, so a fresh install does not fire a false alert.

- Filter noise in the script before anything reaches the agent. A notification the script can settle is a notification the agent never sees.

## Set up the meter reading (Layer A)

- Read the official meter with `subscription-status status`. This is the only supported source for current usage and reset timing.

- Write a small fetcher that converts that reading into a `meter.json` with `usage_pct`, `week_start`, `reset_at` and, when the plan has one, `extra_pool_pct`. Keep the fetcher dumb: fetch, convert, save, nothing else.

- Adapt `scripts/token_pace_check.py` from this skill into the user's workspace. It computes the elapsed ratio, the pace ratio and the end-of-week projection, and writes the status files and history.

- Compute times with fixed-offset arithmetic for the user's timezone instead of a timezone database lookup. A database resolution bug once shifted a reset time by 9 hours while everything else looked correct.

- Use the proven thresholds as the default: caution when the projection reaches 90 percent, or the pace ratio stays at or above 1.2 twice in a row; warning when the projection passes 100 percent, or usage reaches 60 percent by the middle of the week.

- Register the checker as a hook that polls about once an hour and wakes an agent only on a level change. Tell the user plainly which parts are script and which parts are agent before the setup is final.

## Set up the dashboard

- Build the dashboard as a Space or a static page that reads the status JSON and history JSONL the script writes. Regenerate any HTML report inside the script run, never in an agent run.

- Show the current usage, the pace ratio, the end-of-week projection, the reset time and the level on the first screen. Keep charts reading the same files so a new chart never adds a new data path.

- Verify the finished dashboard against the status files: the numbers on screen must match the latest status JSON, not a cached or sample copy.

## Set up the weekly analysis (Layer B)

- Schedule one agent run per week that aggregates the usage records by kind (conversation, subagent, spaces, background jobs and other fixed costs) and writes a breakdown JSON the dashboard reads.

- Present the breakdown in the user's own scale (for example, hundreds of millions of tokens) and keep a calibration note that raw database totals and the official meter do not count the same way. Record the calibration factor from each run instead of silently mixing the two scales.

- Send the weekly report to a dedicated chat for the topic, not the main chat, and stay silent on weeks with nothing worth reporting beyond the standing report the user asked for.

## Explain the cost before anything runs

- State, for each part of the setup, what runs it (script, hook or agent), how often it runs and what wakes the agent. Get the user's go-ahead before registering any recurring agent work.

- Never let a monitor run on a metered external model. A watch that burns what it watches defeats its own purpose.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
