# Change access without changing your work

Treat switching as three separate layers:

```text
Work layer         repository • worktree • transcript • memory • handoff
                         stays in its original location
Client layer       Desktop account/profile OR terminal child process
                         changes through supported controls
Provider layer     identity • model • permissions • billing
                         verified for the chosen route
```

## The switching sequence

1. **Choose the target.** Record Desktop or CLI, provider, account, organisation, model and billing owner. Do not guess from a browser login.
2. **Reach an idle boundary.** Let the current turn finish, save edits and capture pending work. Changing authentication while a task runs can interrupt it.
3. **Record recovery information.** Keep the previous profile and a small handoff; hash explicitly selected files if desired. A hash is not a backup. Existing independent backups remain useful, but this kit does not create bulk copies.
4. **Preview.** For CLI, run `launch` without `--execute`. For Desktop, inspect the connection/account UI and prepare only the intended change.
5. **Resolve conflicts.** Review provider keys, model defaults, settings scope, managed policy, custom hooks and proxies. The launcher stops on settings that could change the account, provider or key, and says why. It lists harmless ones, such as a saved model, under `notes`. It never edits either.
6. **Switch in the requested surface.** Use official Desktop controls or an explicitly executed terminal wrapper. Do not claim a CLI action changed Desktop.
7. **Verify identity and access.** Confirm account/organisation/region/resource, a harmless model response, and the billing route. Provider identity checks alone cannot prove model permissions.
8. **Verify continuity.** Open an old session in the original folder. Check its recent history, constraints, pending work, tool identities and memory references. For a migration, reconcile the full per-session inventory.
9. **Close out honestly.** List what passed and what remains unverified. Stop on missing data or wrong identity.

## CLI example: preview first

Create a private profile file following [scripts](scripts.md). From the kit folder:

```bash
python3 workbench.py launch api \
  --config "$HOME/.config/ai-workbench/profiles.json" \
  --project "$HOME/Documents/MyCodingProject"
```

After reviewing the preview and confirming that no task is running:

```bash
python3 workbench.py launch api \
  --config "$HOME/.config/ai-workbench/profiles.json" \
  --project "$HOME/Documents/MyCodingProject" \
  --execute --confirm-idle
```

For Bedrock/Foundry, also read your provider guardrails and use `--reviewed-provider-policy`. This flag records your acknowledgement; it is not evidence of IAM approval. Identity checks still run. To resume an existing CLI session, supply its verified identifier via `--resume SESSION_ID`. Do not guess an ID from a Desktop record or expect a Codex ID to be a Claude ID.

No `--desktop`, cloud execution, fork, fallback-model, remote-control or permission-bypass flags are forwarded by this helper. Desktop resumption uses the supported app interface.

## What the wrapper isolates—and what it does not

The child receives only the selected provider routing variables. The parent shell is unchanged. Existing `CLAUDE_CONFIG_DIR` is retained to avoid silently switching session stores, unless the profile names its own `config_dir`. The preview shows the folder in use as `claude_folder`. Settings that would replace the chosen provider, account or key cause a stop.

This is **routing isolation**, not a sandbox. Filesystem access, non-routing environment variables, hooks, MCPs, managed policies and OS credential stores retain their own behaviour. Remote managed settings or custom extensions can introduce settings the scanner cannot see. Review those with your administrator. Do not use the wrapper as a security boundary.

Two subscription profiles without `config_dir` check one shared login. They do not keep both accounts signed in. Native account sign-in remains a separate deliberate step.

## Keep two accounts signed in, one folder each

Read [what a separate folder means](providers.md) first: it starts with no history and no settings. This is for terminal Claude only.

1. Keep your main account in the normal folder. Leave its profile unchanged.
2. Create the second folder and sign in to the second account there, once. On macOS or Linux:

```bash
mkdir -p "$HOME/.claude-work"
CLAUDE_CONFIG_DIR="$HOME/.claude-work" claude auth login
```

On Windows, in a new PowerShell window that you close afterwards:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude-work"
$env:CLAUDE_CONFIG_DIR = "$env:USERPROFILE\.claude-work"
claude auth login
```

3. Find the second account's email and organisation ID. Ask **in the same folder**; without it, the command answers for your main account. Copy `email` and `orgId`, and do not share the output.

```bash
CLAUDE_CONFIG_DIR="$HOME/.claude-work" claude auth status --json
```

In the PowerShell window from step 2, type only `claude auth status --json`.

4. Create the second profile in its own file. The wizard asks for the email, the organisation ID and the separate folder:

```bash
python3 workbench.py configure --output "$HOME/.config/ai-workbench/work.json"
```

Choose **1**, and give it a label such as `work`. If you prefer one file for both, edit it by hand so that it looks like this:

```json
{
  "version": 1,
  "profiles": {
    "personal": {"kind": "subscription", "email": "me@example.com", "organization_id": "REPLACE_FIRST_ID"},
    "work": {"kind": "subscription", "email": "me@work.example", "organization_id": "REPLACE_SECOND_ID", "config_dir": "~/.claude-work"}
  }
}
```

5. Preview it:

```bash
python3 workbench.py launch work \
  --config "$HOME/.config/ai-workbench/work.json" \
  --project "$HOME/Documents/MyCodingProject"
```

`claude_folder` must show the second folder. Then launch as usual. The kit checks the account signed in **in that folder** before it starts anything.

Do not set `CLAUDE_CONFIG_DIR` in a shell startup file for this. It would move every terminal session, not only this account's. To go back, launch the first profile again; neither folder is changed by the other.

## If your saved settings belong to another route

A common case: you ran Claude's Bedrock or Foundry setup screen, and now a subscription or API profile stops on `env.CLAUDE_CODE_USE_BEDROCK` or `env.CLAUDE_CODE_USE_FOUNDRY`. You have two choices:

- **Keep both routes.** Give the subscription or API profile its own `config_dir`, as above. Your existing settings stay as they are. The new folder starts with no history.
- **Stop using the old route.** Save a copy of `~/.claude/settings.json`. Then remove the key named in the preview from its `env` block. Also remove a saved `model`, or any `ANTHROPIC_DEFAULT_..._MODEL` value, that names a Bedrock or Foundry model: the other route does not have it. Preview again.

If the file named in the preview is in a project, or in a system folder managed by your company, ask its owner before you change it.

## Move one session between the terminal and Desktop

With a Claude subscription, Claude Code can hand over the **same** session, not a copy:

- **Terminal to Desktop:** type `/desktop` in the session. The terminal session closes and opens in the app.
- **From inside Desktop:** close the session in the terminal, then type `/resume` in a local Desktop session and choose it.

`/desktop` does not work on Bedrock, Foundry or another third-party provider. With a Console account or API key it needs a recent version and may offer a copy instead. See the [official requirements](https://code.claude.com/docs/en/desktop#coming-from-the-cli).

## Rollback

Keep the prior route configured. If verification fails, stop new requests, finish/stop the current task safely and switch through the same supported controls back to the previous profile. Confirm its identity and session visibility again. Never restore a stale whole application directory over new work. Compare files and handoffs before selectively restoring a configuration backup.

Account restrictions, credit exhaustion and missing deployment access are provider-side issues. Switching is only useful when the alternative route is authorised and usable.
