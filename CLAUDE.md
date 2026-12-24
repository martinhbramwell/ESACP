# ESACP — Claude Code Project Context

**Mission**: Self-repairing, AI-assisted platform so a family-owned business can maintain and enhance their heavily customised ERPNext system without depending on any single developer. See `memory/mission_vision.md` for full context.

ESACP is bucket 1 of a three-bucket institutional architecture (decision: [#358](https://github.com/martinhbramwell/ESACP/issues/358)). See the [Three-Bucket Architecture & Bespoke App Repos](#three-bucket-architecture--bespoke-app-repos) section below for the full bucket map, where issues live by app, and the three discipline mechanisms that prevent uncatalogued sprawl.

---

## Session Protocol

At the start of every session, before doing anything else:

1. **Identify the platform** — which controller machine are you on?
2. **Run the sync check**: `bash platforms/kvm/sync_check.sh`
3. **Fix any failures**, commit and push repairs.
4. **State one main objective** for the session.

**One main objective per session** (#763, 2026-12-10). Small repairs to Claude's own tooling found along the way may be fixed in the same session on their own issue and branch when the fix is small (roughly under an hour) and either unblocks the main objective or costs less now than carried forward. Anything bigger gets an issue and is deferred. 1 issue = 1 branch still holds; only "1 session" is relaxed.

**1:1:1 discipline (substantive changes)** — 1 issue = 1 branch = 1 session (the session part relaxed for small tooling repairs, above), for substantive project software: pipeline code, dispatchers, SUT scripts, Ansible plays/roles, SOPS-backed config with runtime effect, pipeline unit tests. Branch from main, PR to merge, clean working tree always. No accumulating uncommitted changes on main.

**Housekeeping bundles (exception)** — a single branch/session MAY close multiple issues when all are housekeeping: documentation scrubs (CLAUDE.md, RUNBOOK, agendas, minutes), wording/terminology fixes, external Claude Code config (`~/.claude/*`), `.gitignore`/pre-commit hygiene, issue grooming. Guardrails: each issue still filed individually; PR titled as a sweep (`chore(housekeeping): …` or `docs(sweep): …`); PR body lists `fixes #A, #B, #C`; no mixing (any substantive code change pulls the bundle back to 1:1:1); per-file size-check ratchet still applies.

**Introspection sidebar (housekeeping, periodic)** — a sidebar session devoted to clearing accumulated carry-forward operator-reminders, fixing recurring drift caught only at verdict-time, and structurally reorganizing memory/process docs that have grown organically. Not aimed at any product feature; aimed at the system that builds product features.

- **Trigger (cadence)** — every 5–7 sessions, OR when carry-forward operator-reminders cross 3+ unresolved items, whichever comes first. The threshold is rough; operator may invoke earlier when the reminder list visibly grows session-over-session without attrition.
- **Mechanical sidebar trigger (diff-based)** — independent of cadence, a session is **definitively** an introspection-sidebar (and not a housekeeping-bundle) if its diff does any of: (a) edits to `MEMORY.md` indexing — adding, removing, or restructuring entries; OR (b) attrition of carry-forward operator-reminders from the next-session agenda — dropping items that have aged out or been terminally homed. If either is touched the session **is** a sidebar even when other housekeeping issues close in the same bundle. The diff is authoritative; tag the close commit accordingly. (ESACP#400 Stage 5 CM-4=A / S66.)
- **Allowed scope** — documentation scrubs (CLAUDE.md, RUNBOOK, agendas, minutes), wording/terminology fixes, structural reorganization of MEMORY.md or other auto-loaded docs, filing tracker issues for observations recycled in carry-forward reminders for ≥2 sessions, dropping resolved or terminally-homed items from carry-forward.
- **Discipline** — same housekeeping-bundle guardrails: each substantive change still its own GitHub issue, each issue still closed by `fixes #N` in its own commit. No mixing with substantive code work; if a substantive bug is discovered mid-sidebar, file it and defer to a dedicated 1:1:1 session.
- **Out of scope** — anything touching pipeline code, dispatchers, SUT scripts, Ansible, or SOPS-backed runtime config. Those follow 1:1:1 discipline regardless of how convenient bundling looks.

**Umbrella branches (multi-session refactors / broad-context work)** — for efforts where unit-level PRs can each pass their own narrow acceptance while still leaving a broad-context integration bug on `main`, use a long-lived umbrella branch off main. Each 1:1:1 unit is a sub-branch of the umbrella; sub-branches merge into the umbrella, not main. The umbrella merges to main only in a deliberate **certification session** (all scoped issues resolved, broad-context acceptance green, `sync_check` green against umbrella tip, explicit user sign-off).

- **When to use** — any of: >3 sub-branches expected; cross-cutting files touched by multiple issues; a broad-context acceptance exists that cannot run per-sub-branch (matrix runs, full-pipeline e2e); or explicit user call at planning time. Otherwise direct-to-main per 1:1:1 or housekeeping rules. Single-issue hotfixes and doc-only PRs always direct to main.
- **Naming** — `umbrella/<short-topic>` (e.g. `umbrella/v16-upgrade`, `umbrella/matrix-run-08`). Single prefix so `git branch --list 'umbrella/*'` enumerates live umbrellas. The `umbrella/*` prefix is **reserved** for branches that actually have sub-branches OR are long-lived across sessions; single-issue / single-session multi-commit work uses `feat/{issue#}-…` or `docs/{issue#}-…` even when the work is doc-flavoured (ESACP#400 Stage 5 DI-2 / S66).
- **Rebase cadence** — on demand, not scheduled: before cutting a new sub-branch off umbrella; when a direct-to-main PR touches files also touched on umbrella; before the certification session. No fixed cron.
- **"Merged" semantics** — per `feedback_pr_merge_before_session_close.md`, "merged" means merged-to-target-branch. A sub-branch's target is its umbrella; the umbrella's target is main. Both must reach non-null `mergedAt` before the respective "done" claims.
- **Retroactive application** — none. Rule applies only to multi-session work **started after** this policy lands. Prior matrix/Gen 3 work stays as-landed.
- **CI / sync_check** — no branch-topology awareness in `sync_check` for this phase; revisit only if merges are later gated on umbrella-tip state.

**Bug workflow** — whenever a bug is found:
1. Open a GitHub issue immediately (`gh issue create --repo martinhbramwell/ESACP`)
2. Fix the code, committing with `fixes #N`
3. Close the issue with the commit hash

Do this at the moment of discovery — not at session end.

**Issues review** — at the start of bug-fixing/infrastructure sessions: `gh issue list --repo martinhbramwell/ESACP --state open` and close any already-resolved issues.

---

## Three-Bucket Architecture & Bespoke App Repos

ESACP is one of three institutional buckets governing ERP-maintenance work for this tenant. Issues, code, and memory live in the bucket that matches the work's scope. The framing is what prevents the Session-13 discovery-gap failure mode (one tracker for everything → uncatalogued sprawl + AI loses thread between sessions). Decision: [#358](https://github.com/martinhbramwell/ESACP/issues/358).

### The three buckets

| # | Bucket | Repo | Scope |
|---|---|---|---|
| 1 | **ESACP-platform** | [`martinhbramwell/ESACP`](https://github.com/martinhbramwell/ESACP) (this repo) | Generic AI-assisted ERP-maintenance toolkit. Pipelines, Cytoscape control plane, observability, QA verdict layer, `sync_check`, audit framework. |
| 2 | **LogiSoluKnowBase** (LSKB) | [`martinhbramwell/LogiSoluKnowBase`](https://github.com/martinhbramwell/LogiSoluKnowBase) (private) | Operating-tenant business logic + Plan B execution. Holds tickets for `returnable`, `route_planner`, sales-partner-commissions, the 31 `in_place_core_edit` drift items, LogiSoluValidations governance. |
| 3 | **ERPNext-generic operational dependencies** | [`martinhbramwell/ce_sri`](https://github.com/martinhbramwell/ce_sri), [`martinhbramwell/ce_sri_svc`](https://github.com/martinhbramwell/ce_sri_svc) | ERPNext-generic operational dependencies. Loosely linked to LogiSolu, no community-product aspiration. |

### Bucket-1 associate: BaRe

[`martinhbramwell/BaRe`](https://github.com/martinhbramwell/BaRe) (backup/restore for ERPNext bench) is institutionally paired with bucket 1 — backup/restore is universal infrastructure, not tenant-specific. Issues filed on BaRe's own tracker. BaRe is modifiable; treat it like ESACP-platform code, not third-party. Memory: [`project_bare_bucket_1_association.md`](https://github.com/martinhbramwell/LogiSoluMemory/blob/main/project_bare_bucket_1_association.md).

### Sibling artifact: LogiSoluMemory

[`martinhbramwell/LogiSoluMemory`](https://github.com/martinhbramwell/LogiSoluMemory) (private) holds Claude Code's behavioral memory for this tenant. Mounted via symlink at `~/.claude/projects/<encoded-controller-path>/memory` → `$BESPOKE_ROOT/LogiSoluMemory`. Standup procedure in that repo's README. Decision: [#359](https://github.com/martinhbramwell/ESACP/issues/359).

### Where issues live by app

| App | Bucket | Tracker |
|---|---|---|
| `BaRe` | 1 (associate) | `martinhbramwell/BaRe` own tracker |
| `ce_sri` | 3 | `martinhbramwell/ce_sri` own tracker |
| `ce_sri_svc` | 3 | `martinhbramwell/ce_sri_svc` own tracker |
| `returnable` | 2 | LogiSoluKnowBase (slated for Plan B Phase 8 elimination) |
| `route_planner` | 2 | LogiSoluKnowBase (slated for Plan B Phase 7 elimination) |

### Four migration operations (Phase 1)

The 32+ open ESACP issues at #358 filing time required four distinct migration moves; the pattern is now reusable for future re-triage:

1. **Consolidation** — BaRe → ESACP-platform bucket-1 association (no repo move; README cross-reference + memory pointer).
2. **Migration** — ESACP → LogiSoluKnowBase (re-file on new tracker; original closed with pointer comment). Cross-repo `fixes` works only when the keyword is in the **commit message body**, not the PR description.
3. **Tracker redirect** — ESACP → `ce_sri` / `ce_sri_svc` (re-file on dependency repo's own tracker).
4. **Methodology-stays** — mixed bucket on ESACP (e.g., #353 Plan B epic: methodology stays on ESACP, execution sub-issues live on LSKB).

Executable pattern: [`project_bucket_2_migration_pattern.md`](https://github.com/martinhbramwell/LogiSoluMemory/blob/main/project_bucket_2_migration_pattern.md). Step 0 = enumerate issues ∪ PRs.

### Three discipline mechanisms (load-bearing together)

All three are required — two-out-of-three is insufficient to prevent the Session-13 failure mode that motivated #358:

1. **Catalog coverage** — every commit on any tracked repo references an issue. `esacp-qa` flags otherwise on the operations it gates (see QA Verdict Contract below).
2. **Bucket-explicit session-start surveys** — each session names the bucket(s) it touches; session-start surveys each bucket's tracker(s) + recent commits + open branches. Driven by `session_buckets.txt` per [`bucket_definitions.md`](https://github.com/martinhbramwell/LogiSoluMemory/blob/main/bucket_definitions.md).
3. **`wip/*` prohibition** — no future uncatalogued sprawl on any tracked repo. Pre-#358 wip-branch consolidation tracked in [`project_wip_consolidation_plan.md`](https://github.com/martinhbramwell/LogiSoluMemory/blob/main/project_wip_consolidation_plan.md).

### Naming and privacy

- `LogiSolu` alias is cleared for public-repo / public-issue use (not a real client name; see `feedback_no_real_client_names.md` in memory dir).
- `LogiSoluKnowBase`, `LogiSoluMemory`, `LogiSoluValidations` repos are **private** under `martinhbramwell/`.
- `ce_sri` / `ce_sri_svc` keep their current GitHub locations.
- Multi-tenant `<Tenant>KnowBase` / `<Tenant>Memory` / `<Tenant>Validations` org placement is a mental placeholder; future tenants stand up their own GitHub orgs.

---

## Current State

| Stage | Status | Description |
|---|---|---|
| Stage 1 / 1.5 | ✅ Complete | VBox/WSL — **permanently retired**, hardware failure 2026-03-17 |
| Stage 2.1 | ✅ Complete | KVM path, WireGuard mesh, observability 27/27 validated |
| Stage 2.2 | ✅ Complete | toshiba hypervisor: saconsole + targets, all MCP servers live |
| Stage 2.2 rebuild | ⚠️ Partial | Hub rebuild proven; Phase 3 (targets) misaligned with pipeline (#185) |
| Stage 2.3 | 🔧 In progress | Cytoscape 4-quadrant control plane + FastAPI backend |
| Stage 2.x | 🔜 Next | CloudStack backend, chaos on KVM, version watchdog |

---

## Architecture

| # | Controller OS | Hypervisor / VPS | Status |
|---|---|---|---|
| 1 | Windows 11 + WSL2 | Hyper-V (replaces VBox) | ⏸ On hold — no hardware |
| 2 | Xubuntu (Mighty) | KVM/libvirt — remote (toshiba) | 🔧 Active |
| 3 | Ubuntu Server | External VPS (iwStack/CloudStack) | 🔜 Planned |
| 4 | macOS | External VPS (iwStack/CloudStack) | 🔜 Planned |

Controllers are bootstrap-only. saconsole manages all sibling VMs after handoff.

**VBox is permanently retired** — do not add VBox-specific code. Scripts in `platforms/vbox/` are reference only.

---

## Key Files

```
hosts_map.yml              # Authoritative host directory — single source of truth
tools/host_identity.py     # Python constants resolved from hosts_map.yml (HUB_KEY, ZONE_DOMAINS, DEFAULT_HYPERVISOR, etc.)
tools/secrets.py           # Build secrets from env vars or config/build_secrets.sops.yml
tools/generate_inventory.py # Derives ansible/inventory/kvm.yml
config/wireguard/          # SOPS/age-encrypted WireGuard keys
config/build_secrets.sops.yml # SOPS-encrypted build passwords (erp_user_pwd, db_root_pwd)
platforms/kvm/             # Bootstrap + differentiation scripts + cloud-init templates
ansible/                   # site-kvm.yml (5 plays), roles, group_vars
docker/observability/      # Compose stack: Prometheus, Grafana, Loki, Alertmanager, etc.
prototypes/cytoscape/      # Cytoscape.js + Vite control plane prototype
tools/api.py               # FastAPI backend (port 8088)
tools/esacp.py             # Unified lab CLI
internal_docs/                      # DiagramDesign.md, FailoverDesign.md, RUNBOOK.md
```

**Domain-specific detail in subdirectory CLAUDE.md files:**
- `platforms/kvm/CLAUDE.md` — toshiba, bootstrap, ERPNext differentiation, WireGuard/iptables/SSH
- `ansible/CLAUDE.md` — plays, roles, MCP configs, MariaDB/nginx_ui/mcp_grafana gotchas
- `docker/observability/CLAUDE.md` — stack ports, Prometheus template, Grafana/Promtail/cAdvisor gotchas
- `prototypes/cytoscape/CLAUDE.md` — zone frames, viewport, selectors, Inspect/Refresh/Destroy
- `tools/CLAUDE.md` — api.py endpoints, esacp.py CLI, generate_inventory.py

---

## Commit Conventions

All commits must:
1. **Conventional Commits** format: `<type>[optional scope]: <description>`
2. **GPG-signed** (`git commit -S`)
3. **Co-author trailer**: `Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>`
4. **Update relevant CLAUDE.md** if the commit changes architecture, key files, stage status, or gotchas

| Type | When |
|---|---|
| `feat` | New capability |
| `fix` | Bug or misconfiguration fix |
| `docs` | CLAUDE.md, RUNBOOK.md, SETUP_GUIDE.md |
| `refactor` | Code restructure, no behaviour change |
| `chore` | Deps, generated files, housekeeping |
| `ci` | Ansible playbook changes, provisioner scripts |

Common scopes: `kvm`, `vbox`, `observability`, `wireguard`, `ansible`, `claude`, `chaos`

---

## Banned Patterns — `sed` and heredocs-as-code

**No `sed`** in any script generated or maintained by this project. Every text transformation must be a Python function (`str.replace()`, `re.sub()`, or a proper parser). `sed` introduces escaping fragility that compounds across SSH, f-string, and heredoc layers.

**No heredocs feeding code** to interpreters (`bench console`, `python`, `mysql`, etc.) through shell layers. Instead:
- Write a standalone `.py` (or `.sql`) file
- Deploy it to the target (SCP, Jinja2 render, or embed in the repo)
- Run it directly: `sudo -u $ERP_USER $BENCH_DIR/env/bin/python /tmp/script.py`

**Why**: Heredocs carrying code through `bash -c "..."` inside Python f-strings create three interacting escaping layers (Python string → shell double-quotes → heredoc body). This is the root cause of #93 and has burned multiple sessions. A standalone file has zero escaping layers.

**Heredocs feeding short data** (a password, a filename) to stdin are acceptable when no code is involved.

**Existing violations**: None — G-pre, H4e, and H4a have all been migrated to standalone Python scripts in `tools/vm_scripts/`.

## Invoke scripts as executables

Every script under `tools/` has `#!/usr/bin/env python3` and is `chmod +x`.
Run them directly:

- ✓ `./tools/esacp.py confirmPrerequisites`
- ✗ `python tools/esacp.py …` (no `python` on PATH)
- ✗ `python3 tools/esacp.py …` (bypasses the shebang contract)

Covers `esacp.py`, `generate_inventory.py`, `host_identity.py`, pipeline
scripts, and every other shebanged Python file. Rationale + recurrence
history: `feedback_invoke_as_executable.md` in project memory (#188).

## Names that explain themselves (#776)

Files, directories, commands, services and database users get **long self-explanatory names** that a newcomer can read without the project's history: `standby_server_tools/replication_repair/`, not `senh-tools/repl_repair/`.

- **Host nicknames are disposable labels** (`senh` = Stg.ErpNext.Host, `erpls`, `enano`, `iriblu`). Name things by role (production, standby, backups server, test site). A nickname belongs only in `hosts_map.yml`, inventories and host-specific config, never as the only name of a path or identifier that outlives the host.
- **Short forms are for typing only:** aliases (BA commands, `.bash_aliases`) and symlinks created at install time on the servers or the controller (as `install.sh` links `/usr/local/sbin/<command>`). The long name stays the primary one.
- **No symlinks committed to a repo** as the short form: repos are also checked out on the Windows machine (CloDex), where git symlinks become plain text files unless Developer Mode and `core.symlinks` are set.
- **Renaming:** `git mv` in a commit of its own, then fix every reference (grep, hooks, hardcoded file lists, inventories, installed copies). Where operators or scripts call the old installed path, leave a symlink from it until the next certification.
- **Apply when creating; rename existing short names deliberately**, as planned work (a tracked review), not one at a time while doing something else.
- Each file opens with a comment that says in plain words what it is for and why it exists.

## Function and script size limits

Any function or standalone script over **50 lines** needs decomposition. This is a gradient, not a cliff:

| Lines | Signal |
|---|---|
| ≤ 50 | Fine |
| 51–70 | Look for a split point |
| 71–100 | Must split before committing |
| 101+ | Reject — decompose into focused units |

`differentiate.sh` (297 lines) is a known violation — it is a pipeline of labelled sections (A, B, C…) that should each be an independent script called from a thin orchestrator. Refactor as sections are next touched.

---

## Architecture Rules — Anti-Spiral Enforcement

These rules prevent the recurring death spiral: fix → patch monolith → monolith grows → refactor → repeat. They are mechanically enforceable. See issues #189–#198 for the Gen 3 pipeline completion plan.

### Where business logic lives

**Business logic lives ONLY in `tools/pipeline/`.** All infrastructure operations (SSH, virsh, subprocess, config mutation, multi-step workflows) must live under `tools/pipeline/`. Specifically:
- Unit functions: `tools/pipeline/stages/*/` — IoC: takes `(Config, Emit) -> TaskResult`
- Stage orchestrators: `tools/pipeline/stages/stage_N_*/` — `__init__.py` composes units
- Macros: `tools/pipeline/macro/` — composes stages
- Orchestration helpers: `tools/pipeline/orchestration/` — non-stage operations (host registration, VM build, destroy)

**Forbidden locations for business logic**: `tools/esacp.py`, `tools/api.py`, `tools/job_worker.py`, `tools/cli/*.py`. These are dispatchers only.

### Dispatcher rules

A dispatcher may ONLY:
1. Parse input (argparse, Pydantic, JSON)
2. Call ONE pipeline primitive or macro
3. Format output for its transport (Rich console, JSON response, log line)
4. Handle transport-specific concerns (HTTP status codes, exit codes, job spawning)

If a dispatcher needs an `if` about VM state, WireGuard config, or any infrastructure concept, that logic belongs in a primitive.

### New operations

1. Write the primitive in `tools/pipeline/` first, with IoC signature
2. Write a colocated test for it
3. Add the thin dispatcher entry that calls the primitive
4. Never write logic in a dispatcher "temporarily"

### No duplication across transports

CLI + API + job_worker calling the same operation MUST call the SAME primitive. They differ only in input parsing, output formatting, and error handling.

### `emit` is the only output mechanism

Pipeline primitives use `emit: Emit` exclusively. Never import Rich, FastAPI, or print in pipeline code.

### Dispatcher file size hard limits

| File | Max lines | Action if exceeded |
|---|---|---|
| `tools/esacp.py` | 150 | Split into `tools/cli/` per-command files |
| `tools/api.py` | 300 | Extract endpoint groups into route modules |
| `tools/job_worker.py` | 100 | Logic has leaked — extract to macro |
| Any `tools/cli/*.py` | 80 | Logic has leaked — extract to primitive |
| Any `tools/pipeline/**/*.py` | 80 | Decompose into smaller units |

`test_*.py` files — and the test harness/runner (`tools/testkit.py`, `tools/run_tests.py`, named in `pre_commit_size_check.py` `TEST_INFRA`) — are **exempt** from these caps (#663): self-run scaffolding adds ~10 mandatory lines and more test coverage is healthy — the cap targets *logic* monoliths, not tests. Tests are guarded by the exec-bit lint + the runner instead.

A pre-commit hook enforces these limits mechanically (see #198).

### No subprocess calls in dispatchers

Any code calling `subprocess.run` with SSH, virsh, ansible-playbook, sops, or any infrastructure tool MUST live in `tools/pipeline/`. The only exception: `api.py` spawning `job_worker.py`.

### Dead code deletion is mandatory

When a primitive is extracted from a monolith, the monolith code it replaces MUST be deleted in the same PR. No commented-out code. No flags. The primitive is the single source of truth.

### Known violations (being resolved by #189–#197)

| File | Current lines | Target | Tracking issue |
|---|---|---|---|
| `tools/esacp.py` | 1677 | ≤150 | #189, #191, #192, #194, #195 |
| `tools/api.py` | 999 | ≤300 | #190, #193, #195 |
| `tools/job_worker.py` | 400 | ≤100 | #192, #193 |
| `tools/install_specific.py` | 721 | ≤50 | #197 |

### Test-execution gate (#663)

Colocated tests (`feedback_tests_with_code`) are only worth anything if something runs them. `./tools/run_tests.py` discovers every `test_*.py` under `tools/` (excluding guest-deployed `tools/vm_scripts/`) and runs each **as an executable** — a missing `+x`/shebang surfaces as a failure, never masked. The gate has three surfaces: **CI** (`.github/workflows/tests.yml`, authoritative, on PR + push to main), **sync_check.sh §18** (session can't start green while the suite is red), and a **pre-commit exec-bit lint** (`tools/pre_commit_exec_check.py`). No pytest — `tools/testkit.py` is the ~50-line stdlib harness that lets `test_*` modules self-run. Detail: `tools/CLAUDE.md`.

### QA Verdict Contract (#341)

An independent second reading where a confident mistake would be expensive, not a permission step (scope narrowed by #763, 2026-12-10). The parent invokes `Agent(subagent_type: "esacp-qa", …)` and acts on the verdict before: a merge into `main`; an umbrella certification merge; anything destructive to a non-disposable host; closing an issue as fixed when the fix was not verified this session. No QA call for commits or pushes to feature or umbrella branches, docs-only syncs, or closing an issue as moot/duplicate/superseded with its evidence cited. Full contract: [`internal_docs/qa-contract.md`](internal_docs/qa-contract.md). Agent definition: [`.claude/agents/esacp-qa.md`](.claude/agents/esacp-qa.md). Verdict log: [`internal_docs/qa-log.md`](internal_docs/qa-log.md).

---

## Global Conduct Rules (enforced — see `~/.claude/CLAUDE.md`)

Act within your domain, confirm at the boundary · Root cause over symptoms · GitHub Issues as institutional memory · No real names in docs · No masking of errors · No modification of third-party code
