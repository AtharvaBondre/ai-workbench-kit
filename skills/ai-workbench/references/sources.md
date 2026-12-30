# Compatibility, sources and verification limits

Prepared **24 November 2026**; Windows rows and Windows facts checked **26 December 2026**; separate folders, settings precedence, model pins, session deletion, import and handoff checked **30 December 2026**. Treat this as a versioned starter kit, not a claim that every future app exposes the same settings.

The v0.2 onboarding workflows add no automatic account changes: configuration and validation are local, while hidden key entry only happens during explicit interactive execution. v0.3 lets the same scripts run on Windows; it adds no new account or credential behaviour. v0.4 accepts existing settings that match the profile, and can start a profile in its own Claude folder; it never creates that folder, signs in or edits settings.

## Verification matrix

| Surface | Evidence in this release | Limit |
|---|---|---|
| Python helpers | Synthetic unit and command-line tests on macOS | No live provider switch or real session mutation performed |
| Claude CLI | Installed help exposes `--model`, `--resume`, auth status `--json`, settings scopes | Entitlement must be checked on the user's installed version |
| Claude subscription sign-in check | On 26 December 2026, the status fields the kit reads (`loggedIn`, `authMethod`, `apiProvider`, `apiKeySource`, `email`, `orgId`) were found in the program code of Claude Code 2.1.325 and 2.1.121, and the signed-out and signed-in replies were exercised on both, on macOS | The official CLI reference documents only some of these fields, so they can change. If a field is missing, the kit stops. No Windows or Linux client was inspected |
| Separate folders, settings precedence, model pins, session deletion | Official authentication, settings, environment-variable, model, Bedrock and Foundry pages and the release notes read on 30 December 2026; synthetic tests of what the kit does with them | Not exercised with two real accounts, a real cloud route or a real expired session. The version numbers quoted come from the release notes |
| Import and session handoff | Official Claude Code and OpenAI pages read on 30 December 2026 | Neither import nor `/desktop` was run for this release |
| Claude Code plugin | Claude Code's own validator passes, including its directory checks; installed into an empty home folder with Claude Code 2.1.325 on macOS and in CI on Ubuntu. Also installed in a signed-in Claude Code session on macOS, where the skill ran a read-only setup check in a live conversation | Only the setup check was run from the plugin in a live conversation, not switching or moving work. Not installed on Windows |
| Codex configuration | Official configuration and auth pages were reachable during preparation | Desktop effective state still requires UI verification |
| Claude provider docs | Official URLs listed below; automated retrieval returned HTTP 403 during preparation | Provider examples require current documentation/installed-client validation before live use |
| Desktop third-party controls | Guided workflow based on observed supported controls; version/edition dependent | No universal Desktop profile API, internal DB importer or silent account switch shipped |
| Linux | Synthetic suite passes on Ubuntu CI with Python 3.11 and 3.13 | Live provider/account changes not tested |
| Windows | Synthetic suite passes on Windows CI with Python 3.11 and 3.13, including a stand-in batch launcher and a directory junction | No real Claude CLI, account, AWS/Azure login or hidden key prompt exercised on Windows; no Credential Manager lookup |
| Windows install and settings locations | Official setup, settings, managed-settings and authentication pages read on 26 December 2026 | Installer options, paths and requirements change; read the official page before installing |
| Subscriptions / models / prices | No fixed entitlement or price assumed | Confirm in the actual account, region and deployment |

The launcher is conservative: it stops on known settings that could change the provider, account or key, and on unavailable identity evidence. Settings that match the profile, or only choose a model, are listed and do not stop it. It does not silently override an existing installation.

## Official sources to check before applying

- [Claude Desktop download](https://claude.com/download)
- [Claude Code setup](https://code.claude.com/docs/en/setup)
- [Claude Code Desktop](https://code.claude.com/docs/en/desktop)
- [Claude Code authentication](https://code.claude.com/docs/en/authentication)
- [Claude Code settings](https://code.claude.com/docs/en/settings)
- [Claude Code settings reference](https://code.claude.com/docs/en/settings-reference)
- [Claude Code environment variables](https://code.claude.com/docs/en/env-vars)
- [Claude Code commands](https://code.claude.com/docs/en/commands)
- [Claude Code managed settings](https://code.claude.com/docs/en/managed-settings)
- [Claude Code model configuration](https://code.claude.com/docs/en/model-config)
- [Claude Code on Bedrock](https://code.claude.com/docs/en/amazon-bedrock)
- [Claude Code on Microsoft Foundry](https://code.claude.com/docs/en/microsoft-foundry)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude Code plugins](https://code.claude.com/docs/en/plugins/install)
- [Anthropic Console](https://platform.claude.com/)
- [Anthropic support](https://support.claude.com/)
- [AWS CLI installation](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- [Azure CLI installation](https://learn.microsoft.com/cli/azure/install-azure-cli)
- [Codex app](https://learn.chatgpt.com/docs/app)
- [Codex authentication](https://learn.chatgpt.com/docs/auth)
- [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
- [OpenAI import guide](https://learn.chatgpt.com/docs/import)
- [Codex skills](https://learn.chatgpt.com/docs/build-skills)
- [Python downloads](https://www.python.org/downloads/)

If a URL moves, navigate from the provider's official documentation home. Do not substitute a third-party blog's schema or a copied secret-bearing configuration. Account purchase, plan names and model availability are external facts, not toolkit features.

Public CI evidence: [initial four-job matrix](https://github.com/AtharvaBondre/ai-workbench-kit/actions/runs/45319287002). Check [the latest CI runs](https://github.com/AtharvaBondre/ai-workbench-kit/actions/workflows/ci.yml) for newer commits.
