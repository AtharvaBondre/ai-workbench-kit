# Changelog

## 0.5.1 — 2026-12-30

- The README and skill guide now explain where the plugin works. On versions of Claude Code that ask, choose **Install for you** to have it in every project. The skill guide also shows how to fix an install that works in one project only. The scripts and skill work as before.
- The Windows guide covers the plugin, troubleshooting covers a plugin that works in one project only, and the maintainer guide lists every place that holds the version number.

## 0.5.0 — 2026-12-30

### Install it as a Claude Code plugin

- One line in Claude Code installs the skill with its guides and scripts: `/plugin install ai-workbench --marketplace AtharvaBondre/ai-workbench-kit`. It contains one skill and no hooks, MCP servers or telemetry. The ZIP, the scripts and the plain skill work as before.
- CI now runs Claude Code's own plugin validator, then installs the plugin into an empty home folder.
- A full new-user run-through led to clearer steps: finding the second account's organisation ID, creating the second profile, leaving a saved Bedrock or Foundry setup, and finding Codex conversation files.
- `check-config` and the wizard warn when an organisation ID looks like a name. A preview says when a separate folder does not exist yet. A wrong file or profile name is named in the message. `compare --output` prints its counts.
- The release check fails if the version number differs between the script, the plugin, the README and this file.

## 0.4.0 — 2026-12-30

### Works with the setup you already have

- **Fewer false stops.** `launch` used to refuse any saved `model`, and any settings written by Claude's own Bedrock setup screen, even for the same account. It now compares each setting with the profile. Matching or harmless settings are listed under `notes`. A setting that could change the account, provider or key still stops the launch, with a reason.
- **Two accounts signed in at once.** A profile can have a `config_dir`, its own Claude folder with its own login, settings and history. The account check runs in that folder. The guides explain what a separate folder does not share.
- **Model pins for Bedrock and Foundry.** `opus_model`, `sonnet_model`, `haiku_model` and `fable_model` set exactly what each short name means. Pins set in the shell were dropped silently; the preview now says so.
- **Deleted sessions.** Claude Code deletes terminal sessions unused for 30 days by default. `doctor` shows your period, and the continuity guide shows how to change it.
- **Import and handoff.** The guides cover the built-in import in both directions, and moving one session between the terminal and Desktop.

### Fixed

- `CLAUDE_CODE_USE_POWERSHELL_TOOL` was mistaken for a provider switch. It stopped a launch, and was removed from the session.
- A company gateway, a policy program and `modelOverrides` are now checked. So are the main checkout's local settings when you work in a git worktree.
- Company policy split into `managed-settings.d` files is now checked.
- A `CLAUDE_CONFIG_DIR` that begins with `~` is refused. Claude Code does not expand it, so the kit was checking a different folder from the one in use.
- Links to OpenAI and Claude pages that had moved.
- The visual guide keeps step numbers going after a command block, and pages with long commands no longer scroll sideways.

### Changed output

In the `launch` preview, each entry in `conflicts` has a `reason`, and `claude_folder` and `notes` are new. Existing profile files work unchanged.

## 0.3.1 — 2026-12-26

### Clearer and stricter subscription check

- When the Claude CLI is signed out, `launch` now says so and gives the sign-in command. Before, it reported a general identity failure.
- A Console API key saved by an earlier sign-in is no longer accepted as a subscription. Claude Code 2.1.121 labels such a key `claude.ai`, so a subscription profile could have started a session billed to the Console.
- A different email, a different organisation, another sign-in method and missing details each have their own message. No message repeats the account it found.
- Corrects a 0.3.0 release note: the fields this check reads are still present in Claude Code 2.1.325, although the official CLI reference does not list all of them.

## 0.3.0 — 2026-12-26

### Windows support for the scripts

- `launch` now runs on Windows. The kit finds `claude`, `aws` and `az` on PATH and starts the file it finds, including `.cmd` batch launchers. A batch launcher only ever receives plain values; anything else stops before a program starts.
- Settings conflicts are checked in the Windows locations: `%USERPROFILE%\.claude`, project `.claude` folders and `C:\Program Files\ClaudeCode\managed-settings.json`.
- Directory junctions are treated like symbolic links: never followed, and refused as a source.
- Text is read and written as UTF-8 on every system. A profile saved with a byte-order mark is accepted.
- `doctor` adds a `windows` section with reminders. The wizard's next-step hint uses `py` and Windows quoting.
- New [Windows guide](skills/ai-workbench/references/windows.md) with every command in PowerShell form, and a Windows page in the visual guide.
- CI now also runs on Windows with Python 3.11 and 3.13. The release checks give the same result on every system; `.gitattributes` keeps line endings identical.

### Known limits on Windows

No saved-key lookup from Windows Credential Manager; use `key_env` with `--ask-key`. Hidden key entry needs PowerShell or Windows Terminal, not Git Bash. No real Claude CLI, account or hidden key prompt has been exercised on Windows; the tests use stand-in launchers and made-up data.

## 0.2.0 — 2026-11-24

### Guided onboarding

- Added a role/surface-based starting guide, full command recipes and a required/optional configuration field reference.
- Added `configure`: explained nonsecret questions for one profile, preview, explicit save, and overwrite protection.
- Added `check-config`: offline structure validation with field-specific repair guidance, no key lookup or provider calls.
- Added `launch --ask-key` for hidden, one-launch API/Foundry key entry in an interactive terminal; no secret arguments or persisted key.
- Unified the AI skill with Desktop-only and deterministic workflows; Desktop users no longer get routed through mandatory Python/CLI setup.
- Distinguished first-time setup acceptance checks from existing-session migration checks.
- Expanded synthetic tests for onboarding, cancellation, configuration validation and hidden-input boundaries.


## 0.1.0 — 2026-11-24

Initial public release.

### Included

- Offline visual guide and 11 canonical walkthroughs for beginners.
- Documentation, dependency-free scripts and a portable AI skill using the same procedures.
- Five named Claude access profiles with four authentication mechanisms.
- Preview-first terminal launch helpers, identity checks and credential references.
- Desktop switching/rollback guidance and honest compatibility boundaries.
- Reference manifests, small handoffs, context continuity checklists and original-path preservation.
- Local Claude/Codex token diagnostics and optimisation guidance.
- Synthetic regression tests, automated release checks, issue templates and community/security documentation.

### Known limits

No universal Desktop account-switch API or native cross-app session importer. No transfer of hidden model state. Subscription labels use the normal OAuth store rather than simultaneous isolated logins. Local usage reports are partial diagnostics, not invoices. Live provider compatibility and account entitlements must be verified in the recipient's environment. Windows uses the manual documentation path.
