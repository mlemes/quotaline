# quotaline

This project adds quota lines to the Claude Code status line for your Claude Pro plan,
Antigravity (`agy`), and Codex CLI on your ChatGPT plan. It shows session and weekly windows
when provided, with model quota fallback for Gemini. An optional [local OmniRoute source](#use-a-local-omniroute-source-optional)
reads explicitly selected accounts instead of the native readers.

[See the 60-second walkthrough](#60-second-walkthrough) of a quota fix that shipped and a regression caught before merge.

```
Claude         session  24% · resets Sun 20:00 | week  41% · resets Thu 21:13
AG Gemini      session   0% · resets Sun 16:02 | week  14% · resets Mon 23:28
AG Claude/GPT  session   0% · resets Sun 16:02 | week  19% · resets Sun 00:50
Codex          session   3% · resets Sun 19:40 | week  12% · resets Fri 08:15
OpenCode Go    session  12% · resets Sun 21:00 | week  34% · resets Wed 09:00
```

**AG Gemini** covers Gemini models when their reported quotas match; differing model quotas
get separate rows. If Google omits the Gemini summary, its row shows `quota` with one reset
time and no weekly value. **AG Claude/GPT** covers Claude and GPT models in Antigravity. **Codex** reads the usage that Codex CLI records on your
machine (see "How it works"). Its second column reads `week` for a weekly window, or the window
length, such as `30d` on the single 30-day window of the free and Go plans.
**OpenCode Go** shows the 5-hour and weekly usage that `https://opencode.ai/inference/go/v1/usage`
reports for your `opencode-go` API key. The key comes from `~/.pi/agent/auth.json` or
`~/.local/share/opencode/auth.json`; the row is hidden without it. The plugin sends the key only
to that URL, at most once every 60 seconds (cache `~/.cache/usage-statusline/opencode.json`).

## Use with antigravity-for-claude-code and the Codex plugin

quotaline was built to pair with two plugins that let Claude Code hand work off to another
agent:

- [antigravity-for-claude-code](https://github.com/yuting0624/antigravity-for-claude-code)
  hands work to Antigravity (`agy`).
- OpenAI's [Codex plugin for Claude Code](https://github.com/openai/codex-plugin-cc) hands
  work to Codex.

With either plugin, a single session draws on more than one quota. quotaline shows your Claude,
Antigravity, and Codex quotas side by side, which helps you see which one has room left and
decide how much work to hand off, before any of them runs out.

To install quotaline with both plugins, run:

```bash
claude plugin marketplace add yuting0624/antigravity-for-claude-code
claude plugin install antigravity@antigravity-for-claude-code
claude plugin marketplace add openai/codex-plugin-cc
claude plugin install codex@openai-codex
claude plugin marketplace add mlemes/claude-plugins
claude plugin install quotaline@mlemes
```

quotaline works on its own as well. It doesn't need either plugin, and it doesn't call them.

## Requirements

- Linux with `python3` 3.13 or later. The Antigravity setup also needs `gdbus` and
  `secret-tool` (`sudo apt install libsecret-tools`).
- A Claude Pro or Max plan for the Claude line, and a logged-in `agy` for the Antigravity lines.
- Optional: Codex CLI, used at least once on this machine, for the Codex line. It needs no setup.

## Install as a Claude Code plugin

1. Add the marketplace and install the plugin:

   ```bash
   claude plugin marketplace add mlemes/claude-plugins
   claude plugin install quotaline@mlemes
   ```

2. In a Claude Code session, run `/quotaline:install`. It copies the code to the
   plugin's data directory, adds a `statusLine` entry to `~/.claude/settings.json`, and sets up
   the Antigravity line. Pass `--no-agy` or `--agy-entry N` as with `install.sh`.
3. Restart Claude Code. The Claude line fills in after the first reply.

A plugin can't set your status line by itself, so step 2 is required. After each plugin update,
run `/quotaline:install --sync` to refresh the installed code copy. This changes no settings
and skips keyring setup; it does nothing if the status line isn't installed. The plugin ships
no hooks, so synchronization is manual. To remove the status line,
run `/quotaline:uninstall`, then `claude plugin uninstall quotaline@mlemes`.

## Marketplace

Quotaline is distributed through the [mlemes marketplace](https://github.com/mlemes/claude-plugins). This repository contains only the Quotaline plugin; the marketplace catalog lives in its own repository.

## Install from a clone

1. Run the installer:

   ```bash
   ./install.sh
   ```

   The installer adds a `statusLine` entry to `~/.claude/settings.json`. Before its first
   change, it saves a backup to `~/.claude/settings.json.bak-usage-statusline`. It then sets
   up the Antigravity line (see the next section). You can run it again safely.
2. Restart Claude Code, or send a message. The Claude line fills in after the first reply.

To remove the status line, run `./install.sh --uninstall`. To skip the Antigravity setup, run
`./install.sh --no-agy`.
The status line runs the code from your clone, so keep the clone in place.

## Use a local OmniRoute source (optional)

Native mode remains the default. To read Claude, Antigravity and Codex subscription quotas
from an existing OmniRoute on `127.0.0.1:20128`, install with `--no-agy` if you do not need
native Antigravity setup, then:

1. In OmniRoute, supply a dedicated key with usage-command permission and an explicit
   allow-list of the connections you intend to display. An inference-capable key can still
   receive HTTP 403 for usage. quotaline does not create keys or change permissions.
2. Save that key in a private file, for example
   `~/.config/usage-statusline/omniroute-usage-key`. Use `chmod 600` on it.
3. Create `~/.config/usage-statusline/omniroute.json` using your exact connection IDs:

   ```json
   {
     "key_file": "/home/you/.config/usage-statusline/omniroute-usage-key",
     "connections": [
       {"provider": "claude", "connection_id": "your-claude-connection"},
       {"provider": "agy", "connection_id": "your-agy-connection", "alias": "work"},
       {"provider": "codex", "connection_id": "your-codex-connection"}
     ]
   }
   ```

   Keep only the connections you want, and protect this file with `chmod 600` too. Supported
   provider names are exactly `claude`, `agy`, and `codex`. An optional short printable
   `alias` appears after each label. Connection IDs select accounts; response order and the
   router's preferred account do not. No provider credentials are copied.

By default, when this file exists, the status line uses only OmniRoute, including on errors. It does not
read Claude stdin usage, Codex transcripts or the Antigravity keyring, and does not run native
quota requests or credential recovery. Invalid config produces a visible configuration error.
Remove or rename the file to restore native mode; native configuration and caches are kept.

If the OmniRoute fetch fails (for example the service is not running), or no OmniRoute row has
live data, quotaline hides all OmniRoute lines, including stale rows, and shows only the native
Claude, Antigravity and Codex rows. Those rows are not tied to the mapped OmniRoute accounts.

quotaline shows a line only when its source is installed and has live quota data. It hides
`n/a (…)` errors, `stale (…)` rows, `no usage yet` and `usage appears after the first reply`,
so a missing or logged-out provider leaves no line. When nothing is usable, it prints nothing.

If OmniRoute omits Argon, you can explicitly add `"native_ag_argon_fallback": true` to this
config. Use this only when local `agy` and the single selected OmniRoute `agy` connection
use the same account: quotaline cannot match their account identities. The default is `false`.
This fallback requires native Antigravity setup and can run its quota requests and credential
recovery. It substitutes only a missing Argon row without a usable router-cached Argon value,
labels it `AG Argon local` with the selected alias, and preserves its native stale annotation.
It never copies native Gemini or Claude/GPT rows, and is disabled when multiple `agy`
connections are selected. Native failures retain the router error or previous local stale row.

If OmniRoute omits the Gemini weekly quota (`gemini_weekly`), you can add
`"native_ag_gemini_fallback": true`. The same account and single-connection rules apply. When
the router's Gemini row has no weekly value, the native `AG Gemini` row replaces it, labeled
`AG Gemini local`, but only if that native row has a weekly percentage. Otherwise the router
row stays. The default is `false`.

quotaline makes one authenticated GET to
`http://127.0.0.1:20128/api/usage/om-usage?format=json`, with a two-second timeout, no proxy
and no redirects. HTTP 401 means check the usage key; HTTP 403 means enable usage permission.
Successful and failed attempts are throttled for 60 seconds when its separate cache is writable.
This reads OmniRoute's cached subscription quotas, never its personal key budget, and makes
no inference call or provider refresh.

The header says `OmniRoute … upstream age unknown`: receipt time does not establish provider
freshness. Failed connections can retain their last complete rows with
`stale (received YYYY-MM-DD HH:MM)` alongside the error, while healthy connections update.
Past reset times do not turn historical percentages into zero. AG Gemini, AG Claude/GPT
and AG Argon update independently: absent windows display `--`; malformed or disagreeing
values, or two absent windows, fail only that row. Failed rows retain their own cached value
and receipt time with a stale marker, or show a row-specific error without history. If all
AG rows fail or the connection is unavailable, cached rows remain alongside an `AG` error.
Argon uses only its explicit weekly meter and has no session. Codex labels longer windows
by duration, such as `30d`.

The private cache is `~/.cache/usage-statusline/omniroute.json`; it stores only selected
formatted rows, opaque connection IDs, a configuration fingerprint and local timestamps.
Neither the key nor raw responses are cached. See [PRIVACY.md](PRIVACY.md) for deletion.

## Set up the Antigravity line

`agy` keeps its OAuth access token in the system keyring. The installer runs
`python3 -m usage_statusline.agy_setup`, which does the following:

1. Lists keyring entry labels and attributes through `gdbus`. It skips the Antigravity IDE's
   **Antigravity Safe Storage** entry.
2. Picks the entry that mentions `antigravity`, `jetski`, or `agy`. If several match, it lists
   them and stops, and you rerun with `./install.sh --agy-entry N`.
3. Reads that entry once to check that it holds a token. It never prints the token.
4. Saves `secret-tool lookup <attributes>` to `~/.config/usage-statusline/agy_token_cmd`.
5. Fetches the Antigravity quota from Google once and prints the resulting line.

The setup needs `secret-tool`. If it's missing, the installer tells you to run
`sudo apt install libsecret-tools`. To set the command by hand instead, write it to
`~/.config/usage-statusline/agy_token_cmd`, or export it as `USAGE_STATUSLINE_AGY_TOKEN_CMD`.
The status line runs it as one program with arguments, without a shell, so pipes and `$VARS`
don't work. Wrap anything more complex in a script and save the script's path.
The status line accepts a plain token, oauth2 JSON with `access_token`, or a
`go-keyring-base64:` value.

The access token expires about an hour after `agy` last refreshed it. On HTTP 401, quotaline
runs `agy models` once without a shell or interactive input, then rereads the keyring token and
retries. This lets `agy` own credential refresh without an open session. The subprocess has a
10-second limit and its process group is terminated afterward. Its output is discarded; `agy`
may write its normal logs/state, initialize its configured plugins, and make its own network
requests. No model prompt is submitted. If `agy` is missing, login was revoked, or refresh fails,
the line reports the failure. HTTP 403 does not trigger a refresh.

When a fetch fails, last successful quota rows remain visible with `stale (updated …)` and the
error. Stale values are historical, even after their reset times pass. Retries are throttled to
once per 60 seconds when the cache is writable. A cache write failure does not hide fresh usage.

## What this plugin runs, reads, writes, and sends

The native paths below apply when `omniroute.json` is absent. Configured OmniRoute mode
uses the separate local read, key file and cache described above; installers still perform
Antigravity setup unless you pass `--no-agy`.

- **Runs:** `install.sh`, only when you run `/quotaline:install` or `/quotaline:uninstall`.
  `install.sh` runs two bundled Python modules, `usage_statusline.settings_entry` (edits
  `statusLine`) and `usage_statusline.agy_setup` (finds the keyring entry). A
  Manual `/quotaline:install --sync` runs `install.sh --sync`, which copies the plugin's Python
  code into its data directory, and only if you already installed. The status line runs
  `python3 -m usage_statusline` from that copy. Nothing is downloaded or installed from a
  package registry. On HTTP 401, it also runs bounded `agy models` as described above.
- **Reads:** the status line JSON that Claude Code sends (for `rate_limits`). During setup, the
  labels and attributes of your keyring entries (through `gdbus`) and the one matching `agy`
  entry (through `secret-tool`). At run time, the saved `secret-tool lookup` command, which
  returns `agy`'s current OAuth access token. The plugin never prints or stores the token. Also
  at most the last 256 KiB of up to 3 of the newest Codex session files under
  `~/.codex/sessions` (or `$CODEX_HOME/sessions`), plus at most one preceding lookbehind byte
  per file to find the record boundary. It uses only the `rate_limits` field of the last
  `token_count` event. It never reads `~/.codex/auth.json`.
- **Writes:** the `statusLine` key in `~/.claude/settings.json`, with a one-time backup,
  `~/.config/usage-statusline/agy_token_cmd` (the lookup command, not the token),
  `~/.cache/usage-statusline/antigravity.json` (formatted lines, successful rows and timestamps),
  temporary files beside that cache for atomic replacement, and the code copy in the
  plugin's data directory.
- **Sends:** quota requests during Antigravity setup and then at most one fetch cycle every
  60 seconds when the cache is writable. A cycle calls
  `https://daily-cloudcode-pa.googleapis.com/v1internal:retrieveUserQuotaSummary` and, when
  Gemini is absent, `v1internal:fetchAvailableModels` on the same host. Both use `POST`, body
  `{}`, `User-Agent: antigravity/cli/1.4.2`, and the `agy` Google access token as a Bearer token.
  This header exposes the Gemini session/week and separate Argon weekly groups; the bare
  `antigravity` header can omit both. An HTTP 401 can trigger one `agy models` refresh and one
  retry of the failed request. These
  internal APIs can change without notice. Without a token command, no requests or refresh
  subprocesses run. quotaline has no telemetry; `agy` retains its own network/state behavior.

## Notes for reviewers

The plugin directory's checks flag the points below. Each one is deliberate, and this section
says why. The code lives in `src/usage_statusline/`, and every file is short enough to read in
full.

### The `agy` token goes to `daily-cloudcode-pa.googleapis.com`

Checks: `MCP_FORWARDS_CREDENTIAL_ENV` on `README.md` and `antigravity.py`.

- **What the credential is.** The OAuth access token that the Antigravity CLI (`agy`) keeps in
  the system keyring (`service=gemini`, `username=antigravity`). Google issues it.
- **Where it goes.** Only to `daily-cloudcode-pa.googleapis.com`, Google's Cloud Code API. The
  host serves the quota endpoints that `agy` also uses. `antigravity.fetch_line` builds
  these requests. The plugin itself never sends refresh credentials; `agy` owns refresh.
- **Why not `user_config`.** The access token expires about one hour after `agy` refreshes it,
  and only `agy` holds the refresh credentials. A value you paste once would stop working
  within the hour. Reading the current token from the keyring at run time is the only way the
  line stays current without the plugin handling refresh tokens itself.
- **What the plugin keeps.** It saves the lookup command (`secret-tool lookup service gemini
  username antigravity`), never the token. It never prints, logs, or caches the token. The
  cache holds only the formatted percentages and reset times.
- **`USAGE_STATUSLINE_AGY_TOKEN_CMD`.** An optional override for that saved command. Its value
  is a command, not a token, and the status line runs it without a shell.
- **When it happens.** Once when you run `/quotaline:install`, which the model can't invoke on
  its own (`disable-model-invocation: true`), and then from the status line. `/quotaline:install --no-agy` skips the keyring
  and the network entirely.

### `install.sh` runs bundled Python

Check: `COMMAND_SCRIPT_NOT_FOLLOWED`.

`install.sh` runs `python3 -m usage_statusline.settings_entry` and
`python3 -m usage_statusline.agy_setup`, both shipped in `src/usage_statusline/`. Editing
`~/.claude/settings.json` needs a JSON parser, and Python's standard library is safer than
`sed` or `jq`. The script has no here-documents, package launchers, package installs, or
downloads, and the Python code uses only the standard library.

### A URL fetch next to a process start

Check: `RUNTIME_FETCH_EXEC` on `antigravity.py`.

`antigravity.py` starts the saved token command without a shell (`shlex.split`, `shell=False`).
On HTTP 401 it can also run the installed `agy models` command once, with no stdin, discarded
output, a 10-second timeout, and process-group cleanup. It rereads the token after successful
refresh. This delegates credential handling to `agy`; quotaline does not implement OAuth or
write the keyring. API responses are parsed with `json.load` into percentages and times;
nothing from them is run or written as code.

### Manual synchronization uses `${CLAUDE_PLUGIN_DATA}`

The status line must keep one path in `~/.claude/settings.json`, but `${CLAUDE_PLUGIN_ROOT}`
changes on every plugin update. `/quotaline:install --sync` copies the plugin's own `src/usage_statusline/` into
`${CLAUDE_PLUGIN_DATA}/src`, and only if you've already installed. It changes no settings
and makes no network requests. No command hooks are shipped; users run synchronization after
updating the plugin so the status line uses the new code.

## How it works

These are the default native readers; optional OmniRoute mode replaces this runtime path.

- The Claude line reads `rate_limits.five_hour` and `rate_limits.seven_day` from the JSON that
  Claude Code sends to the status line. Claude Code provides these fields only for Pro and Max
  plans, and only after the first API response in a session.
- The Antigravity lines call the `v1internal:retrieveUserQuotaSummary` endpoint that `agy` uses.
  It supplies explicit 5-hour and weekly buckets. Some accounts now omit Gemini, so the line
  supplements it with `v1internal:fetchAvailableModels`. Identical Gemini quota/reset pairs
  share a row; differing quotas keep their model labels. Model-level data is labeled `quota`,
  without inventing a weekly window. Missing model fractions remain unknown. Requests and
  token lookups have a 2-second timeout each; credential recovery additionally allows up to
  10 seconds for `agy models`. The cache preserves successful rows during partial failures,
  marks historical rows stale, and throttles retries for 60 seconds. Cache files from 0.2.0
  remain readable.
- The Codex line reads the session transcripts that Codex CLI writes, at
  `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl`. It makes no network request and writes no
  cache. The numbers are as fresh as your last Codex response on this machine. Usage from Codex
  on other machines or ChatGPT on the web appears after your next Codex run here. If a window's
  reset time has passed, the line shows `0%` and `--` for the reset, because the window reset
  since Codex last ran. If `~/.codex/sessions` doesn't exist, there is no Codex line. If it
  exists but holds no usage event yet, the line reads `Codex          no usage yet`. Codex's
  transcript format is internal and undocumented, so it can change between Codex versions. It
  was verified on Codex CLI 0.158.0.
- A missing window shows `--` and keeps its width, so the columns stay aligned.

## 60-second walkthrough

**What shipped.** PR #10 kept a reported 37% session visible when Claude omitted its reset.
All eight original checks passed. Qodo spotted a second case: an out-of-range session reset
hid a valid 41% week. The repair shows the unusable session as `--` and keeps the week:

```text
Missing reset       Claude         session  37% · resets --        | week   --
Out-of-range reset  Claude         session   --                    | week  41% · resets Sat 16:00
```

We merged the repair and later added the second input to the independent checker.
The original code passed 8/9 and the repair passed 9/9.
[Hosted Qodo review after the fix](https://github.com/mlemes/quotaline/pull/10#issuecomment-7050920492)
· [Sonnet’s record of the original finding](https://github.com/mlemes/quotaline/pull/10#pullrequestreview-5999597550)
· [Ninth case and replay results](https://github.com/mlemes/quotaline/pull/29)

**What CI stopped.** In a deliberate rehearsal, PR #13 treated a reported zero as missing.
The checker from the passing base caught exactly the one mismatch predicted across the same
eight cases used on PR #10. The weekly reading survived, but the session lost its zero:

```text
Expected  Claude         session   0% · resets --        | week  41% · resets Sat 16:00
Observed  Claude         session   --                    | week  41% · resets Sat 16:00
```

The project orchestrator closed PR #13 unmerged. [Prediction](https://github.com/mlemes/quotaline/issues/11)
· [Failed check](https://github.com/mlemes/quotaline/actions/runs/44840329330/job/136646885266)
· [Closed PR](https://github.com/mlemes/quotaline/pull/13)

<details>
<summary>Replay the original eight checks on both revisions</summary>

Use Bash, Git, Python 3.13+ and Docker. The clone and first image pull require internet access.
The checker runs synthetic input in a pinned container with networking disabled.

```bash
(
  set -e
  cd "$(mktemp -d)"
  git clone --quiet https://github.com/mlemes/quotaline.git passing
  cd passing
  git switch --quiet --detach 98d0ec29de7688e9fca79e1e93a08e9ee3540c37
  git fetch --quiet origin refs/pull/13/head
  git worktree add --quiet --detach ../stopped d8e63915a15a29842538670820631ab23b1fb1dd
  python3 -I -B scripts/quota_acceptance.py . --container
  python3 -I -B scripts/quota_acceptance.py ../stopped --container
)
```

The passing revision prints `OK: 8 cases passed` and exits 0. The rehearsal prints
`FAILED 1/8 cases: zero-reset-omitted-plus-41-week-fixed-reset` and exits 1.

</details>

<details>
<summary>Replay the Codex fix</summary>

[PR #14](https://github.com/mlemes/quotaline/pull/14) hid the Codex row when the newest
record had no usage. With Bash, Git and Python 3.13+, run the same six checks against
both revisions. Each Python invocation takes one candidate checkout path, writes temporary
synthetic session records and substitutes the other provider readers. Only the clone needs
network access.

```bash
(
  set -e
  cd "$(mktemp -d)"
  git clone --quiet https://github.com/mlemes/quotaline.git
  cd quotaline
  git worktree add --quiet --detach ../before 98d0ec29de7688e9fca79e1e93a08e9ee3540c37
  git worktree add --quiet --detach ../repaired e388075006547274291a0140fffe8341c0fb8bac
  before_status=0
  python3 -I -S -B scripts/replay_codex.py ../before > ../before.log || before_status=$?
  cat ../before.log
  echo "Before exit $before_status (expected 1)"
  test "$before_status" -eq 1
  grep -Fxq '3/6 checks passed' ../before.log
  python3 -I -S -B scripts/replay_codex.py ../repaired
  echo "Repaired exit 0"
)
```

Before the fix, **3/6** pass. The newest empty record leaves a Codex row visible, so the
42% Claude peer also fails the check that it appears alone. An unusable weekly window
erases a valid 30-day reading in the same slot. The repaired head passes **6/6**.
Reported zero, rollover zero and single-window alignment pass on both revisions.

</details>

## Acceptance checks

`scripts/quota_acceptance.py` runs the real status-line CLI in a fresh interpreter and compares
exact stdout, empty stderr and the exit status. The baseline controls cover a normal fixed-reset
line and hidden reset-only, empty and malformed input. The full run also covers a 37% window
with its reset omitted or null, an aligned 0% session with an unknown reset and a 41% week
with a fixed reset, and missing usage with no invented rate. A ninth case checks that an
out-of-range session reset hides the session while the valid 41% week stays visible.

```bash
python3 scripts/quota_acceptance.py . --controls-only
python3 scripts/quota_acceptance.py .
python3 scripts/quota_acceptance.py . --container
```

Use the host commands for sources you trust. The checker uses a UTC/C locale, and host mode
starts with an empty HOME and working directory. Container mode fetches the pinned Linux x64
Python image if needed, then mounts only the candidate `src` read-only for offline execution.

The checker exits `0` when every case passes, `1` for a candidate mismatch, and `2` for an
inconclusive setup or invocation. A setup failure before the first case exits `2` without
printing case rows. After the suite starts, a per-case timeout or invocation error in either
mode, or container status 125, 126 or 127 in container mode, stops the run with
`INCONCLUSIVE <case>: <reason>` and preserves earlier results. Count only the case rows printed before that stop. Those reserved container statuses have ambiguous
attribution. Older checker logs may have counted these runner errors as candidate failures.

GitHub Actions runs candidate controls in a restricted container. Independent acceptance uses
the checker from the exact base commit and the CLI from the exact head commit. The independent
job is skipped during bootstrap while the base lacks a checker. The PR can change the
`pull_request` workflow, so review workflow changes before relying on this check for a merge
decision.

### Installed status-line smoke

`.github/workflows/installed-statusline-smoke.yml` runs hourly at minute 23, on scoped pull
requests, and on demand. It checks out the candidate with credentials disabled, then runs
`scripts/installed_statusline_smoke.py` in the same pinned, network-disabled Python 3.13
container as the acceptance controls. The smoke runs the real
`bash install.sh --no-agy --dest DIR` once with an empty temporary HOME, parses the generated
`statusLine.command`, verifies its `PYTHONPATH` is the installed `DIR/src`, then runs that exact
command once per case from outside the checkout with a stripped environment. Both synthetic
inputs report a 41% week resetting at `1738425600`. The first reports a 0% session with no
reset. The second reports 37% with an out-of-range reset of `1e18`. The session becomes
unknown and the valid week stays visible. Each invocation must exit 0, write nothing to stderr
and print its exact row with a trailing newline.

```text
Claude         session   0% · resets --        | week  41% · resets Sat 16:00
Claude         session   --                    | week  41% · resets Sat 16:00
```

The job checks the checkout SHA against the triggering commit and reports it in the run log and
summary.

To reproduce with Docker from the repository root:

```bash
docker pull python:3.13-slim@sha256:48d884813cf44e927cf64c5529dd630dd3b18338c6dc727991eef9b71e934a20
docker run --rm --interactive --pull=never --network none --read-only \
  --cap-drop ALL --security-opt no-new-privileges --user 65534:65534 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777 \
  --mount type=bind,src="$PWD",dst=/candidate,readonly --workdir /candidate \
  --env HOME=/tmp --env TZ=UTC --env LC_ALL=C --env LANG=C \
  --env PYTHONIOENCODING=utf-8 --env PYTHONUTF8=1 \
  python:3.13-slim@sha256:48d884813cf44e927cf64c5529dd630dd3b18338c6dc727991eef9b71e934a20 \
  python3 -I -B scripts/installed_statusline_smoke.py
```

### Verify the Codex tail boundary

From a clean clone, use Python 3.13 or later. Creating a virtual environment with pip
requires `venv` and `ensurepip`. On Debian or Ubuntu these can require the matching
`python3.X-venv` package. The clone and initial pytest installation require network access.
The five boundary cases use synthetic files and run offline without provider accounts.

```bash
git clone --quiet https://github.com/mlemes/quotaline.git
cd quotaline
python3 -m venv .venv
. .venv/bin/activate
python -m pip install pytest
python -m pytest tests/test_codex.py -k 'tail_aligned or tail_partial'
```

If `ensurepip` is missing and you already have `uv`, run this from the clone instead:

```bash
uv run --no-project --python python3 --with pytest python -m pytest tests/test_codex.py -k 'tail_aligned or tail_partial'
```

## Privacy

quotaline sends no data to its author and has no telemetry. [PRIVACY.md](PRIVACY.md) lists what it
reads, stores, and sends, and how to delete it.

## License

MIT. See `LICENSE`.
