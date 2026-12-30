# Release verification — 0.5.1, 0.5.0, 0.4.0, 0.3.1, 0.3.0 and 0.2.0

## 0.5.1 — Where the plugin works

Date: 30 December 2026.

- The 0.5.0 plugin was installed from GitHub in a signed-in Claude Code 2.1.325 session on macOS. The skill ran a read-only setup check in a live conversation and changed nothing. The install was for one project, so the plugin was off in other folders. The documented command turned it on everywhere.
- The commands to change and remove the scope were run in an empty home folder.

**Not verified:** switching accounts or moving work from the plugin in a live conversation, and installing it on Windows.

## 0.5.0 — Claude Code plugin

Date: 30 December 2026.

- `claude plugin validate . --profile directory --strict` passes with Claude Code 2.1.325.
- The plugin was installed from the repository folder into an empty home folder on macOS, without signing in. Claude Code listed one skill, no hooks and no MCP servers. CI repeats this on Ubuntu.
- New-user run-through: an AI agent with no earlier knowledge of the kit followed the public documents from the release ZIP, in an empty home folder, with a stand-in `claude` for launches. It completed all six journeys: plugin, scripts, existing settings, two accounts, old sessions, and Codex to Claude. It reported 12 problems, all since addressed. A wrong account, a missing folder and a signed-out folder all stopped. This is not the same as a person's first use.

**Not verified:** using the skill from the plugin in a signed-in conversation, installing it on Windows, and a listing in Anthropic's directory.

## 0.4.0 — existing setups, separate folders, model pins

Date: 30 December 2026. No test suite was run on a local computer; use the CI results for the commit as the evidence that the tests pass.

- Before the change, version 0.3.1 was run offline with made-up settings. It refused a saved `model`, and refused the settings that the Bedrock setup screen writes for the same account. After the change, the same made-up settings pass, and a subscription profile still stops on them.
- Synthetic tests in `tests/test_real_setups.py` cover each accepted and refused setting, the separate folder, model pins and the retention report. They check that no setting's value is printed.
- A separate AI-assisted code review found eight problems before release. Two were stops from 0.3.1 that the first draft had weakened: a Bedrock model address in another AWS account, and `CLAUDE_CONFIG_DIR` in a settings file. All eight were fixed, with tests for the seven code problems.
- The rule that a settings file replaces a launcher's variables, the separate-folder behaviour, the 30-day deletion, and the import and handoff commands come from the official pages listed in the sources guide, read on 30 December 2026.

**Not verified:** two real accounts signed in at once, a real Bedrock or Foundry session with pins, a real import, a real `/desktop` handoff, and an actual deletion after 30 days.

## 0.3.1 — subscription sign-in check

Date: 26 December 2026. This resolves the uncertainty recorded under 0.3.0 below.

- The program code of two installed clients, Claude Code 2.1.325 and 2.1.121, was read. Both print `loggedIn`, `authMethod` and `apiProvider`, and add `email` and `orgId` for a `claude.ai` sign-in. The help of both lists `--json`.
- Both clients exit with code 1 when signed out and still print JSON. The new signed-out message was confirmed against both on macOS.
- In 2.1.121, a Console API key saved by `/login` is reported as `authMethod: "claude.ai"` with an `apiKeySource`. The check now refuses it.
- Synthetic tests in `tests/test_subscription.py` cover each accepted and refused reply. Use the CI results for the commit as the evidence that they pass.

- With the maintainer's permission, the check was also run against one real signed-in subscription account on macOS, with both clients. The matching profile was accepted; a wrong email and a wrong organisation were each refused with their own message. No account details were printed or recorded.

**Not verified:** no session was launched and no model was called. The Console-key case rests on the program code and synthetic replies. No Windows or Linux client was inspected.

## 0.3.0 — scripts on Windows

Date: 26 December 2026. No test was run on a local computer for this revision; the evidence is the public CI. Only the guide and the release manifest were regenerated locally.

### Passed

[CI run 51889904479](https://github.com/AtharvaBondre/ai-workbench-kit/actions/runs/51889904479) on [pull request 1](https://github.com/AtharvaBondre/ai-workbench-kit/pull/1): both Windows jobs and both Ubuntu jobs passed, with Python 3.11 and 3.13. Use the pull request's checks for the macOS jobs and for later commits.

- **64 automated tests on Windows, none skipped.** On Ubuntu and macOS the four tests that need a real Windows command interpreter are skipped.
- On a real Windows machine: a stand-in `claude.cmd` batch launcher is started through `launch --execute` and receives the expected arguments and a child-only key; a stand-in `az.cmd` returns its identity reply as JSON; a directory junction is recognised, excluded from a folder inventory and refused as a source; the command-line entry point, `init`, `snapshot`, `compare` and `handoff` run end to end.
- Simulated on every system: batch launchers are refused values with spaces or special characters; a real program receives values unchanged; a missing program is named; settings are looked up under `%USERPROFILE%` and `Program Files`; the wizard's next-step hint uses Windows wording.
- On every system: a profile saved with a byte-order mark is accepted, usage logs are read as UTF-8, and written files have identical bytes.
- The release checks (links, private-data patterns, guide freshness, manifest hashes) give the same result on Windows as elsewhere.
- Official setup, settings, managed-settings and authentication pages were read on 26 December 2026 for the Windows install options, requirements and file locations quoted in the Windows guide.
- The Windows page of the offline visual guide was opened in a browser: its three tables, ten command blocks and links render, with no sideways scrolling at a narrow width.

### Not verified on Windows

No real Claude CLI was started. No real account, AWS or Azure login was used. The hidden key prompt was not typed into on Windows; CI has no interactive console. Nobody has yet followed the Windows guide from start to finish on a real Windows computer. Saved-key lookup from Windows Credential Manager is not implemented.

### Found while checking sources, not changed

The official CLI reference read on 26 December 2026 describes `claude auth status` as printing JSON by default. It does not list a `--json` flag, nor the `loggedIn`, `email` and `orgId` fields that this kit's subscription check reads. The check was not re-tested against a current client for this revision. It stops rather than guesses when the reply differs, so a subscription profile may refuse to launch on a newer client until this is reviewed.

## 0.2.0

Date: 24 November 2026. Local host: macOS. The public repository also defines an Ubuntu/macOS CI matrix for Python 3.11 and 3.13; use its run results as the platform evidence. Tests use Python standard library and synthetic temporary files only.

## Passed

The earlier v0.1 [public CI run 45319287002](https://github.com/AtharvaBondre/ai-workbench-kit/actions/runs/45319287002) passed all four combinations: Ubuntu/macOS with Python 3.11/3.13. For this revision, use the [latest commit-specific CI results](https://github.com/AtharvaBondre/ai-workbench-kit/actions/workflows/ci.yml). Local v0.2 checks below use synthetic data; provider calls are mocked.

- **48 automated tests**: release inventory exclusions, symlink rejection, manifest drift, internal links, private-data patterns; isolated child routing; all five named profiles; mocked identity/launch orchestration; preview without key lookup; identity mismatch stops; settings conflict stops; null/unknown identity schemas; malformed/incomplete token counters; Claude message deduplication; Codex cumulative deltas; exclusive private writes; manifest append/change/missing detection; original-file preservation; portable skill installation; CLI option-like model rejection; guided configuration for each route; cancellation and overwrite protection; missing/placeholder field errors; malformed schema rejection; hidden-key input and child-only credential propagation.
- Skill frontmatter validation with the skill-creator validator.
- All local Markdown reference links resolve.
- Shareability pattern scan: no personal home path, original private company/person labels, non-example emails or recognised private-key/token patterns found.
- Offline visual guide checked in a browser: the new path selector, field-reference tables and complete command recipe render and link correctly. The earlier v0.1 layout/access-selector checks remain historical evidence.
- Independent skill pressure test: passes both with and without the new skill on core safety reasoning. The test did **not** establish that the earlier baseline was unsafe.
- Independent implementation review found malformed-counter, relative-config-path, nullable-identity and installed-command usability issues. Regression tests were added, fixes applied and the same reviewer verified all original reproductions were resolved.

- Independent v0.2 novice walkthrough: actual configure → check-config with synthetic HOME, offline preview, mocked hidden-key launch, and actual pseudo-terminal hidden input all passed. The review found a missing CLI prerequisite and two ambiguous descriptions; these were corrected before packaging. Desktop-only instructions require no Python, CLI or profile JSON.

Reproduce tests from the project root:

```bash
python3 -m unittest discover -s tests -v
python3 build_guide.py
python3 scripts/release_check.py
```

## Boundaries of the evidence

No real provider credentials were used. No billable model test, live sign-in, Desktop setting change, application-store mutation, real session import or account migration was performed for this release. This is a tested local helper and guidance kit, not a certification that all providers work in a particular account or Desktop build.

Desktop third-party support, actual CLI auth schema, model entitlement, effective managed policy, billing and session continuity require verification on the recipient's installation. The synthetic suite also passed on Ubuntu CI; for 0.2.0, Windows had the manual guide path only. The usage adapters are partial diagnostics, not billing reconciliation or complete prompt/subagent accounting.

The pattern scan is a useful release check, not a mathematical proof that arbitrary future edits contain no secrets. Keep real profiles and reports outside the release directory.
