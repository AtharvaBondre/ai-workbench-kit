# Windows: setup and commands

**Using only Claude Desktop or Codex Desktop?** Nothing on this page applies to you. Follow Path A or B in [Choose your path](choose-path.md); the steps are the same on Windows.

This page is for people who want to run the kit's scripts on Windows. The scripts work the same way as on macOS and Linux. Only the way you type the commands differs. If you work inside WSL, use the macOS/Linux [recipes](recipes.md) instead, because WSL is Linux.

## What to type differently

The other guides show macOS/Linux commands. On Windows, in PowerShell, make these swaps:

| The other guides show | On Windows type | Why |
|---|---|---|
| `python3` | `py` | The usual Windows command for Python. If `py` is not recognised, use `python` |
| `"$HOME/..."` | `"$env:USERPROFILE\..."` | Your user folder, normally `C:\Users\your-name` |
| A `\` at the end of a line | Put the whole command on one line | PowerShell does not continue a line with `\` |
| `mkdir -p FOLDER` | `New-Item -ItemType Directory -Force FOLDER` | Creates the folder, and any missing parent folders |
| `chmod 700 FOLDER` | Nothing | A folder inside your user folder is, by default, readable only by your account and administrators |
| A macOS Keychain entry | `key_env` with `--ask-key` | Looking up a saved key is macOS-only in this release |

These commands are written for PowerShell. In the older Command Prompt, write `%USERPROFILE%` in place of `$env:USERPROFILE`.

## 1. Install only what you need

| You want to | Install | How to check |
|---|---|---|
| Run the helper scripts | Python 3.11 or newer, from [python.org](https://www.python.org/downloads/) or the Microsoft Store | `py --version` |
| Start terminal Claude through a profile | The Claude Code CLI, from the [official setup page](https://code.claude.com/docs/en/setup) | `doctor` shows `executables.claude: true` |
| Use the Bedrock or Foundry route | The AWS CLI or Azure CLI your organisation approved | `doctor` shows `aws` or `az` as `true` |

If typing `python` opens the Microsoft Store, Python is not installed yet. Install it, then close and reopen PowerShell.

When this page was checked on 26 December 2026, the official setup page listed a native PowerShell installer (recommended), WinGet (`winget install Anthropic.ClaudeCode`) and npm, for Windows 10 version 1809 or later. It also said Git for Windows is optional: without it, the Claude CLI uses PowerShell as its shell tool. Read the official page before installing, because these details change.

After installing anything, close and reopen PowerShell so it can find the new program.

## 2. Open PowerShell in the kit folder

1. Download the [latest release](https://github.com/AtharvaBondre/ai-workbench-kit/releases/latest) ZIP.
2. Right-click the ZIP and choose **Extract All**. The scripts do not run from inside the ZIP.
3. Open the extracted `ai-workbench-kit` folder in File Explorer.
4. Click the address bar, type `powershell` and press Enter. A PowerShell window opens in that folder.

Then run:

```powershell
py --version
py workbench.py --help
py workbench.py doctor
```

Expected: Python 3.11 or newer, the kit's command list, and a `doctor` report. `doctor` is offline and changes nothing. On Windows the report has an extra `windows` section with reminders.

## 3. Create and check one profile

```powershell
py workbench.py configure
```

The questions are the same as in [recipe A](recipes.md). For an API or Foundry profile, the wizard offers one credential choice on Windows: an environment variable **name**. Enter a name such as `WORKBENCH_ANTHROPIC_KEY`. Do not enter the key itself. The wizard saves only when you type `save`.

```powershell
py workbench.py check-config --config "$env:USERPROFILE\.config\ai-workbench\profiles.json"
```

Expected: `valid: true` and `authentication: "not checked"`. This checks the file's structure only.

## 4. Preview, then launch

Use your real project folder in place of the example. Preview first:

```powershell
py workbench.py launch api --config "$env:USERPROFILE\.config\ai-workbench\profiles.json" --project "$env:USERPROFILE\Documents\MyCodingProject"
```

Expected: `mode: "preview"`, no conflicts, no login or key prompt, Desktop unchanged.

**The next command starts live terminal Claude and can consume API credits.** Run it only when no other task is running and this is the route you intend:

```powershell
py workbench.py launch api --config "$env:USERPROFILE\.config\ai-workbench\profiles.json" --project "$env:USERPROFILE\Documents\MyCodingProject" --execute --confirm-idle --ask-key
```

At the hidden prompt, paste your key (right-click, or Ctrl+V) and press Enter. Nothing appears while you paste; that is intended. The key is used for that one launch and is not saved.

Use PowerShell or Windows Terminal for `--ask-key`. Git Bash cannot hide typed input, so the kit refuses to ask for a key there.

Bedrock and Foundry profiles also need `--reviewed-provider-policy`, as described in [recipe B](recipes.md).

## 5. The other commands

Choose a private folder for reports. A folder directly inside your user folder is a good choice. If your Documents folder is synced by OneDrive, files saved there are uploaded to OneDrive, and these reports contain private paths.

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\AI-Workbench-Private"
```

Record the current state of a file, then compare later:

```powershell
py workbench.py snapshot "$env:USERPROFILE\Documents\MyCodingProject\handoff.md" --output "$env:USERPROFILE\AI-Workbench-Private\before.json"
py workbench.py compare "$env:USERPROFILE\AI-Workbench-Private\before.json"
```

Make a private usage report from a session log you select:

```powershell
py workbench.py usage "C:\path\to\selected\session.jsonl" --source claude --days 7 --output "$env:USERPROFILE\AI-Workbench-Private\usage-week-01.json"
```

Review Codex settings without changing them:

```powershell
py workbench.py codex-review --config "$env:USERPROFILE\.codex\config.toml"
```

To use the AI skill in Claude Code, install the plugin. Type this in a Claude Code session, not in PowerShell, and choose **Install for you** if it asks:

```text
/plugin install ai-workbench --marketplace AtharvaBondre/ai-workbench-kit
```

The plugin install has not been tested on Windows yet. If it does not work, preview and then install the plain skill instead. Do not use both:

```powershell
py workbench.py install-skill --target "$env:USERPROFILE\.claude\skills"
py workbench.py install-skill --target "$env:USERPROFILE\.claude\skills" --apply
```

Each command behaves as described in the [script reference](scripts.md) and the [recipes](recipes.md).

## What the kit does differently on Windows

- **Finding programs.** The kit looks up `claude`, `aws` and `az` on your PATH and starts the file it finds. Some installers provide a batch launcher (`claude.cmd`, `az.cmd`). The kit passes a batch launcher only plain values: letters, digits and `. _ - : / @ [ ]`. If a model name or session name contains anything else, the kit stops with a message and starts nothing. The native Claude installer provides `claude.exe`, which has no such limit.
- **Settings it checks before a launch.** `%USERPROFILE%\.claude`, the `.claude` folders in your project and its parent folders, and `C:\Program Files\ClaudeCode\managed-settings.json` with its `managed-settings.d` folder. A profile's own `config_dir` is checked in place of `%USERPROFILE%\.claude`. It cannot see policy that your organisation delivers another way, such as through device management.
- **Links.** Symbolic links and directory junctions are never followed. A link given as a source is refused.
- **File privacy.** Windows has no `chmod`. Files the kit writes take the permissions of their folder, so keep profiles and reports inside your user folder.
- **Text files.** A profile saved as UTF-8 is accepted, with or without a byte-order mark. A file created with `>` in Windows PowerShell 5.1 is saved in a different encoding and is rejected; save it again as UTF-8.

## Not available on Windows in this release

- Looking up a saved key in Windows Credential Manager. Use `key_env` with `--ask-key`, or a variable your own approved secret tool already sets.
- Hidden key entry in Git Bash.

## What has been tested

The automated tests run on GitHub's Windows machines with Python 3.11 and 3.13. They use made-up data only. They include starting a real batch launcher with a child-only key, reading an identity reply through a batch launcher, and refusing to follow a directory junction.

They do **not** include a real Claude CLI, a real account, a real AWS or Azure login, or typing into the hidden key prompt on Windows. Check those on your own computer with the preview-first steps above.

## If something goes wrong

| What you see | What to do |
|---|---|
| `py` is not recognised | Try `python`. If that also fails, install Python and reopen PowerShell |
| Typing `python` opens the Microsoft Store | Python is not installed. Install it, then reopen PowerShell |
| `can't open file ... workbench.py` | PowerShell is not in the extracted kit folder. Repeat step 2 |
| `executables.claude` is `false` after installing | Close and reopen PowerShell. Run `where.exe claude` to see whether Windows can find it |
| `... is a batch launcher on this computer ...` | A value contains a space or special character. Use a plain value, or install the native Claude CLI |
| `Cannot read a required JSON file ...` | Check the path. If you edited the file, save it as UTF-8 |
| `--ask-key requires an interactive terminal` | Run the command yourself in PowerShell or Windows Terminal, not Git Bash, and do not pipe anything into it |
| `Output parent must already exist` | Create the folder first with `New-Item -ItemType Directory -Force` |

For every other symptom, use [troubleshooting](troubleshooting.md).
