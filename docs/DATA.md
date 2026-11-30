# Data dictionary

This project stores no datasets. Native mode reads Claude/Codex JSON and Google quota endpoints.
Optional OmniRoute mode reads only the selected local quota snapshots described below.

## Claude Code status line input (stdin)
- Source: Claude Code sends this JSON on each status line run. See https://code.claude.com/docs/en/statusline.
- Last checked: 2026-09-27, Claude Code v2.1.283

| Field | Type | Notes |
|---|---|---|
| `rate_limits.five_hour.used_percentage` | number | 0 to 100 |
| `rate_limits.five_hour.resets_at` | int or null | Optional Unix epoch seconds |
| `rate_limits.seven_day.used_percentage` | number | 0 to 100 |
| `rate_limits.seven_day.resets_at` | int or null | Optional Unix epoch seconds |

**Quirks:**
- `rate_limits` is present only for claude.ai Pro and Max subscribers, and only after the
  session's first API response.
- Each window can be absent independently. Claude Code drops a window once its `resets_at`
  time passes.
- A malformed window shows the usual placeholder while a valid sibling still displays. This
  covers nonobject windows, percentages that cannot be represented as finite numbers, and
  invalid reset types or timestamps. An omitted or null reset displays as `resets --`.

## Antigravity `retrieveUserQuotaSummary` response (used)
- Source: `POST https://daily-cloudcode-pa.googleapis.com/v1internal:retrieveUserQuotaSummary`
  with a Bearer token, `User-Agent: antigravity/cli/1.4.2`, and body `{}`.
- Verified live on 2026-10-18: HTTP 200 with Gemini, Claude/GPT and separate Argon groups.

| Field | Type | Notes |
|---|---|---|
| `groups[].displayName` | string | `Gemini Models`, `Claude and GPT models` |
| `groups[].description` | string | For example `Models within this group: Gemini Flash, Gemini Pro` |
| `groups[].buckets[].bucketId` | string | `gemini-5h`, `gemini-weekly`, `3p-5h`, `3p-weekly`, `gemini-argon-wtu-weekly` |
| `groups[].buckets[].window` | string | `5h` or `weekly` |
| `groups[].buckets[].resetTime` | string | RFC 3339 UTC |
| `groups[].buckets[].remainingFraction` | number | 0 to 1. Treated as exhausted when missing |
| `description` | string | Top-level: "Within each group, models share a weekly limit and a 5-hour limit..." |

**Quirks:**
- Gemini Flash and Pro shared one summary group in September. The bare `antigravity`
  User-Agent returned only Claude/GPT on October 17; the CLI header restored Gemini and
  exposed a separate Argon weekly group on October 18. Missing Gemini still triggers model fallback.
- Adding a `metadata` field to the request body returns HTTP 400. Send `{}`.
- The status line labels groups by the `bucketId` prefix (`gemini-argon-` before `gemini`,
  then `3p`) and falls back to `displayName` for unknown groups. Argon has its own `AG Argon`
  row; its weekly-only bucket leaves the session window absent.
- An unused 5-hour window shows `remainingFraction: 1`, and its `resetTime` rolls to about
  5 hours after the request until first use. Measured on 2026-09-27: Gemini weekly 14% used,
  Claude/GPT weekly 19% used.

## Codex session transcript `token_count` event (used)
- Source: Codex CLI writes `$CODEX_HOME/sessions/YYYY/MM/DD/rollout-<time>-<uuid>.jsonl`
  (`CODEX_HOME` defaults to `~/.codex`), one JSON object per line. The status line reads at
  most the last 256 KiB of up to 3 of the newest files, plus at most one preceding lookbehind
  byte per file for the record boundary, and keeps the last matching event.
- Verified on 2026-09-28 with Codex CLI 0.158.0, from `codex exec` runs on the free plan and, after an upgrade and a fresh `codex login`, on the Go plan.

| Field | Type | Notes |
|---|---|---|
| `type` | string | `event_msg` |
| `timestamp` | string | RFC 3339 UTC. Base for the older `resets_in_seconds` |
| `payload.type` | string | `token_count` |
| `payload.rate_limits` | object or null | Null events are skipped |
| `payload.rate_limits.limit_id` | string | `codex`. Other IDs are skipped |
| `payload.rate_limits.plan_type` | string | `free` and `go` measured. Not used |
| `payload.rate_limits.primary`, `.secondary` | object or null | One window each |
| `<window>.used_percent` | number | 0 to 100 |
| `<window>.window_minutes` | int | 300 (5 hours) and 10080 (week) on paid plans, 43200 (30 days) on free and Go |
| `<window>.resets_at` | int | Unix epoch seconds. Older versions write `resets_in_seconds` instead |

**Quirks:**
- The free and Go plans each have one 30-day `primary` window and a null `secondary`, with no
  5-hour window. Measured on 2026-09-28: `used_percent` 0.0, `window_minutes` 43200 on both.
- After a plan upgrade, Codex keeps logging the old `plan_type` and limits until you run
  `codex logout` and `codex login`. Measured on 2026-09-28: a run after the upgrade still
  logged `free`, and the first run after a fresh login logged `go`.
- A window of 1440 minutes or less goes to the `session` column, and a longer one to the
  second column, labeled `week` or `<days>d`.
- The numbers are only as fresh as the last Codex response on this machine. A past `resets_at`
  means the window has reset since then, so the line shows `0%` and `--`.
- If neither slot in the latest matching `token_count` snapshot has a displayable reading,
  the status line hides the Codex row. It uses the latest snapshot even when older events
  contain usage.
- Before the first Codex run, `~/.codex/sessions/` doesn't exist, and the `threads` table in
  `~/.codex/state_5.sqlite` is empty. The rollout path is also stored there, in
  `threads.rollout_path`.
- Transcripts hold the full prompts and replies, and they can reach several MB. Never read a
  whole file.

## Antigravity `fetchAvailableModels` response (used when Gemini summary is absent)
- Source: `POST https://daily-cloudcode-pa.googleapis.com/v1internal:fetchAvailableModels`
  with a Bearer token. `agy` calls this endpoint, as seen in `~/.gemini/antigravity-cli/cli.log`
  on 2026-09-27.
- Verified live on 2026-09-27: HTTP 200 with 27 models, on both `daily-cloudcode-pa` and
  `cloudcode-pa`. The request body is `{}`, and no project ID is needed.

| Field | Type | Notes |
|---|---|---|
| `models.<id>.quotaInfo.remainingFraction` | number | 0 to 1. Can be missing when the quota is exhausted |
| `models.<id>.quotaInfo.resetTime` | string | RFC 3339 UTC, for example `2026-09-27T18:00:00Z` |

**Quirks:**
- The request needs a non-default `User-Agent`. With the default `Python-urllib/3.x`, Google
  returns HTTP 403 even with a valid token. Requests use `User-Agent: antigravity/cli/1.4.2`
  for consistency with the complete summary response.
- An unused model shows `remainingFraction: 1` and a `resetTime` about 5 hours after the
  request, so the window rolls forward until first use. The endpoint shows no weekly window,
  so the fallback displays `quota` and a reset time without claiming a weekly window.
  Gemini entries with identical fractions and reset times share one row; distinct values
  retain model names. Missing model fractions remain unknown, rather than implying zero usage.
- `v1internal:retrieveUserQuota` also works. It returns `{"buckets": [{"modelId",
  "remainingFraction", "resetTime", "tokenType": "WTUS"}]}`, including some internal
  `chat_NNNNN` IDs without `resetTime`.
- The `agy` model IDs seen on 2026-09-27 are `gemini-3.8/3.7/3.6-flash-{high,medium,low}`,
  `gemini-3.1-pro-{high,low}`, `claude-sonnet-4-6`, `claude-opus-4-6-thinking`, and
  `gpt-oss-120b-medium`.
- `agy` stores the OAuth token in the system keyring (log line `keyringAuth: loaded token`).
  Entry attributes: `service=gemini`, `username=antigravity`, and
  `xdg:schema=org.freedesktop.Secret.Generic`, with an empty label. The secret is JSON:
  `{"auth_method": "consumer", "id_token", "token": {"access_token", "expiry",
  "refresh_token", "token_type"}}`. The access token lasts about one hour, and only `agy`
  refreshes it.

## Antigravity cache

`~/.cache/usage-statusline/antigravity.json` stores `fetched_at` (last attempt epoch seconds),
`line` (rendered output), and `successful` (label to `[formatted row, observation epoch]`).
Legacy `fetched_at`/`line` caches remain readable. Successful rows survive failed cycles;
historical rows display their observation timestamp and a stale marker. Writes replace the
file atomically. Storage failures do not prevent rendering, but disable the persistent throttle.
On HTTP 401, one bounded `agy models` invocation owns credential refresh before the plugin
rereads the token. No token, account identifier or raw model response is cached.

## Optional OmniRoute config and usage response (0.3.0)

Source: authenticated GET
`http://127.0.0.1:20128/api/usage/om-usage?format=json`, verified live October 18–19, 2026.
Two-second timeout; no environment proxy or redirect. No upstream observation timestamp is
provided. This endpoint reads OmniRoute's cache without triggering provider refresh.

Config `~/.config/usage-statusline/omniroute.json` contains `key_file` (absolute or leading-`~`
path) and nonempty `connections` with exact `provider`, `connection_id`, optional printable
`alias`. Providers are `claude`, `agy`, `codex`; duplicate selected IDs and unknown fields
are invalid. The key is read separately, never copied into the cache.

| Response field | Meaning |
|---|---|
| `allowed` | Must be exactly boolean true |
| `providers[]` | Connection snapshots; exact `connectionId` and `provider` must match config |
| `providers[].quotas` | Subscription windows/models for that connection |
| `provider` | Router preference; ignored |
| `personal` | Router key budget; ignored |
| Claude `session (5h)`, `weekly (7d)` | `used` percent, `total=100`; both required |
| Codex `session`, `weekly` | `used` percent, `total=100`; at least one required |
| Codex `windowSeconds` | Positive integer; <=86400 goes to session, longer to second column; `week` for 604800, otherwise whole-day label such as 30d |
| AG model `remainingPercentage` | Authoritative percentage remaining; used=100-remainingPercentage; integer used/total 1000 are rounded |
| AG `gemini_weekly`, `claude_gpt_weekly`, `gemini_4_argon_weekly` | Explicit distinct weekly aggregates |
| Quota `resetAt` | ISO8601 datetime with explicit timezone; local display only |

Percentages must be finite numbers in [0, 100], excluding bool. Unlimited, missing or malformed
required quotas do not imply 0%. Optional Claude/Codex remainingPercentage must agree with
used within 0.1 point. Past resets retain historical usage; receipt does not prove freshness.

AG Gemini session requires agreeing `gemini-*` model percent/reset pairs excluding
`gemini-4-argon-*`; Claude/GPT requires agreeing `claude-*`/`gpt-*` pairs. Unknown/internal
keys are ignored. Missing or inconsistent required family/weekly values fail the complete
connection. Argon has only its explicit weekly aggregate, never a model-derived session.

## OmniRoute cache

`~/.cache/usage-statusline/omniroute.json` contains version 1, a canonical configuration
fingerprint, `attempted_at`, rendered `line`, and `connections` selected-connection records with
`rows` and `received_at`. Selected opaque IDs identify records; no key/path/raw response or
unselected account is stored. Configuration changes invalidate scope. Failed attempts also
throttle 60 s. Unreadable/corrupt/future timestamps are misses. Atomic 0600 replacement and
best-effort writes preserve output if storage fails. Failed connections retain their pristine
last successful rows marked `stale (received …)` plus error; other connections can update.

## OpenCode Go `GET /inference/go/v1/usage` response (used)
- Source: `GET https://opencode.ai/inference/go/v1/usage` with `Authorization: Bearer <opencode-go key>`.
  Shape taken from `quality-agent-stack` `agentops/go_usage.py`. Not yet verified live by this project.

| Field | Type | Notes |
|---|---|---|
| `usage.rolling`, `.weekly`, `.monthly` | object | Exactly these three periods. The line shows `rolling` and `weekly` |
| `<period>.status` | string | Must be `ok`, else the row is `n/a (ValueError)` |
| `<period>.percent` | number | 0 to 100 |
| `<period>.resetsAt` | string | RFC 3339 with timezone |

**Quirks:** redirects are rejected so the key never leaves `opencode.ai`.
