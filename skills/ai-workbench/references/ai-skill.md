# Use the same toolkit through an AI assistant

The bundled **ai-workbench** skill has four modes: setup, switch access, preserve/continue work, and review usage. It contains the full script, guides and examples. It needs no MCP server. Install it as a Claude Code plugin **or** as a plain skill, not both.

The assistant must first choose Desktop or terminal and human-guided or automated work. Desktop-only users do not need Python, `doctor` or profile JSON. All modes use the same [configuration reference](configuration.md), [recipes](recipes.md) and acceptance checks.

## Install as a Claude Code plugin

This is the simplest way for Claude Code, on macOS, Linux and Windows. In a session, type:

```text
/plugin install ai-workbench --marketplace AtharvaBondre/ai-workbench-kit
```

That one line needs Claude Code 2.1.275 or later. On an older version, use two lines:

```text
/plugin marketplace add AtharvaBondre/ai-workbench-kit
/plugin install ai-workbench@ai-workbench-kit
```

You can also run these in a normal terminal as `claude plugin marketplace add ...` and `claude plugin install ...`.

### Choose where it works

Before version 2.1.339, Claude Code asks where to install the plugin. Later versions install it for every project when you use the lines above.

| Choice | Where the plugin works |
|---|---|
| **Install for you** (user scope) | Every project on this computer. Choose this if you are not sure |
| **Install for all collaborators on this repository** (project scope) | The current project only. It adds an entry to the project's `.claude/settings.json`, which you may share with others |
| **Install for you, in this repo only** (local scope) | The current project only, for you |

**Works in one project but missing in others?** Run this in a normal terminal. Then restart Claude Code, or type `/reload-plugins` in an open session:

```bash
claude plugin install ai-workbench@ai-workbench-kit --scope user
```

`claude plugin list` may then show it twice. To keep only the new one, run this from the project folder where you first installed it. Use `local` in place of `project` if that was your choice:

```bash
claude plugin uninstall ai-workbench@ai-workbench-kit --scope project
```

### What to expect

- **What you get:** one skill with its guides and scripts. No hooks, MCP servers, background programs or telemetry. The guides need nothing else; the scripts need Python 3.11 or later.
- **Its name:** `/ai-workbench:ai-workbench`. Claude can also use it when you describe the task in plain words.
- **What it costs:** its short description is added to every session, about 55 tokens by Claude Code's own estimate. The full instructions load only when the skill is used.
- **Updates:** `/plugin marketplace update ai-workbench-kit`, then choose **Update now** on the plugin in the `/plugin` screen. In a normal terminal: `claude plugin marketplace update ai-workbench-kit`, then `claude plugin update ai-workbench@ai-workbench-kit`.
- **Remove it:** `/plugin uninstall ai-workbench@ai-workbench-kit`, then `/plugin marketplace remove ai-workbench-kit` to forget the source as well. Your profiles and reports are stored elsewhere and stay.
- **A separate Claude folder** ([config_dir](switching.md)) has its own plugins. Install it there too if you want it for that account.

Already copied the skill with `install-skill`? Remove that copy yourself first, so that Claude does not list the same skill twice.

## Install as a plain skill

From the project folder, preview a Claude Code installation:

```bash
python3 workbench.py install-skill --target "$HOME/.claude/skills"
```

On Windows, type `py` in place of `python3` and `$env:USERPROFILE` in place of `$HOME`; see the [Windows guide](windows.md).

Apply the small package copy:

```bash
python3 workbench.py install-skill --target "$HOME/.claude/skills" --apply
```

For Codex, choose a supported skill directory, such as `$HOME/.agents/skills`, and verify discovery using your installed client's documentation. Custom Claude/Codex configuration locations may use different directories. The command does not guess them. It refuses existing destinations rather than replacing another skill.

The installed copy is self-contained; its internal links stay valid after extraction. Keeping multiple runtime copies is a deliberate installation choice, not a transcript migration. Updates require comparing the old skill and replacing it through your normal reviewed process; the installer does not silently overwrite it.

## Invoke it

In a local Claude Code session, type `/ai-workbench:ai-workbench` for the plugin, or `/ai-workbench` for the plain skill. In Codex, use `$ai-workbench` or its skill picker if supported. If it does not appear, inspect the selected project's runtime/skill discovery settings. Follow the client's reload instructions after tasks are idle; do not reset a session to discover a skill.

Example requests:

> Use ai-workbench to set up Claude Desktop Code using my subscription. Keep it on this computer and preserve my existing projects. Inspect first; do not change accounts until the proposed target is clear.

> Use ai-workbench to switch this local Desktop setup from API to Bedrock. I have authorised the intended account. Preserve the API profile and my current sessions, then verify one resumed workflow before calling it ready.

> Use ai-workbench to continue these selected Codex sessions in Claude. Keep the original folders, create small private handoffs, and list any source history or tools that cannot be verified.

> Use ai-workbench to review seven days of local token metadata. Do not send transcripts to another service, compact sessions or install plugins. Reconcile billing separately.

## What the assistant may do

Read the relevant guide, run offline checks, inspect supported UI, prepare small handoffs, and apply the changes you authorise. It must distinguish script preview from execution and actual Desktop state from terminal state.

Installing a skill does not automatically change configuration, enforce a spending cap, make a shared account private, or cause every session to read the usage policy. Confirm it is discovered and invoked. The assistant itself consumes normal model usage, even when the local script does not.

## If skills are unavailable

An assistant that can read local files can follow the package manually. Paste:

> Read `skills/ai-workbench/SKILL.md` in the extracted kit. I want [Claude Desktop / Codex Desktop / terminal]. Use the relevant guide and explain each required configuration field. Use `check-config` for script profiles, preview before executing, and never request a secret in chat. Report exactly what was verified.

Replace the bracketed choice. If the assistant has no filesystem or computer-control access, it can guide you, but cannot perform local actions. You can always use the same documentation and scripts without AI.

## Recommended AI sequence

1. Choose the actual product/surface and new setup versus existing-work migration.
2. Read only its relevant path; do not install every provider.
3. Explain required identifiers and secret references before collecting values.
4. For scripts, create a reviewed profile, run offline validation, then preview. For Desktop, inspect supported controls instead.
5. Perform only authorised live changes and verify the account/model/session results separately.
6. Preserve the original workflow and clearly label anything still unverified.
