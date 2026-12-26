# Compatibility, sources and verification limits

Prepared **24 November 2026**; Windows rows and Windows facts checked **26 December 2026**. Treat this as a versioned starter kit, not a claim that every future app exposes the same settings.

The v0.2 onboarding workflows add no automatic account changes: configuration and validation are local, while hidden key entry only happens during explicit interactive execution. v0.3 lets the same scripts run on Windows; it adds no new account or credential behaviour.

## Verification matrix

| Surface | Evidence in this release | Limit |
|---|---|---|
| Python helpers | Synthetic unit and command-line tests on macOS | No live provider switch or real session mutation performed |
| Claude CLI | Installed help exposes `--model`, `--resume`, auth status `--json`, settings scopes | Entitlement must be checked on the user's installed version |
| Claude subscription sign-in check | On 26 December 2026, the status fields the kit reads (`loggedIn`, `authMethod`, `apiProvider`, `apiKeySource`, `email`, `orgId`) were found in the program code of Claude Code 2.1.325 and 2.1.121, and the signed-out and signed-in replies were exercised on both, on macOS | The official CLI reference documents only some of these fields, so they can change. If a field is missing, the kit stops. No Windows or Linux client was inspected |
| Codex configuration | Official configuration and auth pages were reachable during preparation | Desktop effective state still requires UI verification |
| Claude provider docs | Official URLs listed below; automated retrieval returned HTTP 403 during preparation | Provider examples require current documentation/installed-client validation before live use |
| Desktop third-party controls | Guided workflow based on observed supported controls; version/edition dependent | No universal Desktop profile API, internal DB importer or silent account switch shipped |
| Linux | Synthetic suite passes on Ubuntu CI with Python 3.11 and 3.13 | Live provider/account changes not tested |
| Windows | Synthetic suite passes on Windows CI with Python 3.11 and 3.13, including a stand-in batch launcher and a directory junction | No real Claude CLI, account, AWS/Azure login or hidden key prompt exercised on Windows; no Credential Manager lookup |
| Windows install and settings locations | Official setup, settings, managed-settings and authentication pages read on 26 December 2026 | Installer options, paths and requirements change; read the official page before installing |
| Subscriptions / models / prices | No fixed entitlement or price assumed | Confirm in the actual account, region and deployment |

The launcher is conservative: it stops on known conflicting model/provider settings and unavailable identity evidence. This can require a manual configuration review before it is useful on an existing customised installation. It does not silently override that installation.

## Official sources to check before applying

- [Claude Desktop download](https://claude.ai/download)
- [Claude Code setup](https://code.claude.com/docs/en/setup)
- [Claude Code Desktop](https://code.claude.com/docs/en/desktop)
- [Claude Code authentication](https://code.claude.com/docs/en/authentication)
- [Claude Code settings](https://code.claude.com/docs/en/settings)
- [Claude Code managed settings](https://code.claude.com/docs/en/managed-settings)
- [Claude Code model configuration](https://code.claude.com/docs/en/model-config)
- [Claude Code on Bedrock](https://code.claude.com/docs/en/amazon-bedrock)
- [Claude Code on Microsoft Foundry](https://code.claude.com/docs/en/microsoft-foundry)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Anthropic Console](https://platform.claude.com/)
- [Anthropic support](https://support.claude.com/)
- [AWS CLI installation](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- [Azure CLI installation](https://learn.microsoft.com/cli/azure/install-azure-cli)
- [Codex app](https://developers.openai.com/codex/app/)
- [Codex authentication](https://developers.openai.com/codex/auth/)
- [Codex configuration reference](https://developers.openai.com/codex/config-reference/)
- [Codex skills](https://developers.openai.com/codex/skills/)
- [Python downloads](https://www.python.org/downloads/)

If a URL moves, navigate from the provider's official documentation home. Do not substitute a third-party blog's schema or a copied secret-bearing configuration. Account purchase, plan names and model availability are external facts, not toolkit features.

Public CI evidence: [initial four-job matrix](https://github.com/AtharvaBondre/ai-workbench-kit/actions/runs/45319287002). Check [the latest CI runs](https://github.com/AtharvaBondre/ai-workbench-kit/actions/workflows/ci.yml) for newer commits.
