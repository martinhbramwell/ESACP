#!/usr/bin/env bash
# sync_check.sh — KVM/Xubuntu (<controller>) platform sync check
#
# Run at the start of every session before doing any other work.
# Objective: verify the toshiba-hosted ESACP estate matches expected state.
# If any check fails, fix it before proceeding.
#
# Usage (from project root or any directory):
#   bash platforms/kvm/sync_check.sh
#
# Sections:
#   1.  Git state
#   2.  Local tooling (SOPS/age, Ansible, virsh)
#   3.  SSH keys
#   4.  SOPS decryption
#   5.  toshiba reachability
#   6.  toshiba — LUKS disk + libvirt pool
#   7.  VMs on toshiba (derived from hosts_map.yml)
#   8.  WireGuard — local interface + handshake
#   9.  WireGuard mesh — ping all peers (derived from hosts_map.yml)
#   9b. WireGuard hub peer drift — hub live peers vs inventory spokes
#  10.  Observability stack (hub)
#  11.  ERPNext sites — HTTPS reachability (derived from hosts_map.yml)
#  12.  MCP endpoints — all SSE servers in ~/.claude/settings.json
#  13.  GitHub MCP server (binary + settings.json + token)
#  14.  Cloudflare MCP (binary path, cf-mcp-refresh functional test)
#  15.  Telegram notification channel (bot token + API reachability)
#  16.  Cytoscape prototype API (localhost:8088)
#  17.  Claude in Chrome — ERPNext site view
#  18.  Colocated test suite (#663 — tools/run_tests.py)
#  19.  Branch-base currency   20. Plan-substrate currency
#  21.  Memory index load limits (#772 — tools/memory_index_lint.py)
#
# Sections 5–12 live in sync_check_hypervisor.sh and 16–17 in sync_check_lab_ui.sh;
# both are skipped (and reported) while hosts_map.yml sets hypervisor_paused (#766).

PASS=0; FAIL=0; WARN=0

ok()   { echo "  ✅  $*"; PASS=$((PASS+1)); }
fail() { echo "  ❌  $*"; FAIL=$((FAIL+1)); }
warn() { echo "  ⚠️   $*"; WARN=$((WARN+1)); }
hdr()  { echo ""; echo "── $* ──────────────────────────────────────────"; }
fix()  { echo "      Fix: $*"; }

_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ── Configuration (from hosts_map.yml + env overrides) ────────────────────────
# shellcheck source=config.sh
source "${_SCRIPT_DIR}/config.sh"

# Hypervisor pause (ESACP#766): hosts_map.yml `hypervisor_paused: true` skips every
# section that needs the hypervisor or its VMs. Each skip is printed and counted.
PAUSED=0
paused_or_source() {  # <section label> <file>
    if [[ -n "${ESACP_HYPERVISOR_PAUSED}" ]]; then
        hdr "$1"
        echo "  ⏸   paused — hosts_map.yml hypervisor_paused (remove it to re-enable)"
        PAUSED=$((PAUSED+1))
    else
        # shellcheck source=/dev/null
        source "${_SCRIPT_DIR}/$2"
    fi
}

echo ""
echo "ESACP KVM Platform (Mighty → toshiba) — Sync Check"
echo "==================================================="

# ── 1. Git ────────────────────────────────────────────────────────────────────
hdr "1. Git"

cd "${PROJ_ROOT}"

BRANCH=$(git rev-parse --abbrev-ref HEAD)
[[ "${BRANCH}" == "main" ]] && ok "On main branch" \
    || warn "On branch '${BRANCH}' — expected main"

git fetch --quiet origin 2>/dev/null
LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse origin/main 2>/dev/null || echo "unknown")
[[ "${LOCAL}" == "${REMOTE}" ]] && ok "Up to date with origin/main" \
    || warn "Local differs from origin/main — pull or push needed"

DIRTY=$(git status --porcelain)
if [[ -z "${DIRTY}" ]]; then
    ok "Working tree clean"
else
    warn "Uncommitted changes present"
    git status --short
fi

# ── 2. Local tooling ──────────────────────────────────────────────────────────
hdr "2. Local tooling"

command -v ansible-playbook &>/dev/null \
    && ok "ansible-playbook: $(ansible --version | head -1)" \
    || fail "ansible-playbook not found — install Ansible"

if command -v sops &>/dev/null; then
    _sops_out=$(sops --version --check-for-updates 2>/dev/null)
    ok "sops: $(echo "$_sops_out" | head -1)"
    _sops_update=$(echo "$_sops_out" | grep -i 'new version' | sed 's/^\[info\] //' || true)
    [[ -n "$_sops_update" ]] && warn "sops update available — $_sops_update" \
        && fix "https://github.com/getsops/sops/releases"
else
    fail "sops not found — install sops (see SETUP_GUIDE.md)"
fi

command -v virsh &>/dev/null \
    && ok "virsh available (local KVM tools present)" \
    || warn "virsh not found — local KVM management unavailable"

[[ -f "${ANSIBLE_DIR}/ansible.cfg" ]] \
    && ok "ansible/ansible.cfg present" \
    || fail "ansible/ansible.cfg missing"

grep -q "community.sops.sops" "${ANSIBLE_DIR}/ansible.cfg" 2>/dev/null \
    && ok "ansible.cfg: community.sops vars plugin enabled" \
    || { fail "ansible.cfg missing community.sops vars plugin — SOPS secrets will be undefined"
         fix "Add to ansible.cfg [defaults]: vars_plugins_enabled = host_group_vars,community.sops.sops"; }

# ── 3. SSH keys ───────────────────────────────────────────────────────────────
hdr "3. SSH keys"

[[ -f "${SSH_KEY}" ]] \
    && ok "${SSH_KEY} present (KVM Ansible key)" \
    || fail "${SSH_KEY} missing — Ansible KVM plays will fail"

# ── 4. SOPS decryption ────────────────────────────────────────────────────────
hdr "4. SOPS / age"

[[ -f "${HOME}/.config/sops/age/keys.txt" ]] \
    && ok "Age key present at ~/.config/sops/age/keys.txt" \
    || fail "Age key missing — SOPS decryption will fail (see SETUP_GUIDE.md)"

sops -d "${PROJ_ROOT}/config/wireguard/keys.sops.yml" &>/dev/null \
    && ok "config/wireguard/keys.sops.yml decrypts OK" \
    || fail "keys.sops.yml decryption failed — WireGuard key deployment will fail"

sops -d "${ANSIBLE_DIR}/group_vars/all.sops.yml" &>/dev/null \
    && ok "ansible/group_vars/all.sops.yml decrypts OK" \
    || fail "all.sops.yml decryption failed — secrets (Telegram, Grafana, nginx) will be undefined"

paused_or_source "5–12. Hypervisor, VMs, WireGuard, hub, lab sites, hub MCP" sync_check_hypervisor.sh

# ── 13. GitHub MCP server ─────────────────────────────────────────────────────
hdr "13. GitHub MCP server"

GITHUB_MCP_BIN="${ESACP_GITHUB_MCP_BIN:-/usr/local/bin/github-mcp-server}"
if [[ -x "${GITHUB_MCP_BIN}" ]]; then
    _ghver=$("${GITHUB_MCP_BIN}" --version 2>/dev/null | awk '/Version:/{print $2}')
    ok "github-mcp-server ${_ghver} present"
else
    fail "github-mcp-server not found at ${GITHUB_MCP_BIN}"
    fix "bash platforms/kvm/prepare_hypervisor.sh (or install manually from github/github-mcp-server releases)"
fi

if grep -q 'github-mcp-server' "${HOME}/.claude/settings.json" 2>/dev/null; then
    ok "github MCP entry present in ~/.claude/settings.json"
else
    fail "github MCP not configured in ~/.claude/settings.json"
    fix "Add github-mcp-server entry (type: stdio) with GITHUB_PERSONAL_ACCESS_TOKEN"
fi

if gh auth status &>/dev/null; then
    ok "github token — authenticated (gh auth status OK)"
else
    fail "github token — not authenticated"
    fix "Run: gh auth login"
fi

# ── 14. Cloudflare MCP ────────────────────────────────────────────────────────
hdr "14. Cloudflare MCP"

if command -v npx &>/dev/null; then
    ok "npx available ($(npx --version 2>/dev/null))"
else
    fail "npx not found — Cloudflare MCP requires Node.js/npm"
    fix "Install Node.js: https://nodejs.org"
fi

CF_REFRESH="${HOME}/.local/bin/cf-mcp-refresh"
if [[ -x "${CF_REFRESH}" ]]; then
    ok "cf-mcp-refresh present at ${CF_REFRESH}"
else
    fail "cf-mcp-refresh not found at ${CF_REFRESH}"
    fix "GH #50: copy tools/cf-mcp-refresh to ~/.local/bin/ and chmod +x"
fi

# Claude Code reads mcpServers from ~/.claude.json (NOT ~/.claude/settings.json)
# This has caused silent MCP failures multiple times — see feedback_mcp_settings_location.md
CLAUDE_JSON="${HOME}/.claude.json"
if python3 -c "import json; d=json.load(open('${CLAUDE_JSON}')); assert 'cloudflare' in d.get('mcpServers',{})" 2>/dev/null; then
    ok "cloudflare MCP entry present in ~/.claude.json"
else
    fail "cloudflare MCP not configured in ~/.claude.json (Claude Code ignores ~/.claude/settings.json for MCP)"
    fix "Add mcpServers.cloudflare to ~/.claude.json — see feedback_mcp_settings_location.md"
fi

# Also check grafana and github while we're here
for srv in grafana github; do
    if python3 -c "import json; d=json.load(open('${CLAUDE_JSON}')); assert '${srv}' in d.get('mcpServers',{})" 2>/dev/null; then
        ok "${srv} MCP entry present in ~/.claude.json"
    else
        warn "${srv} MCP not configured in ~/.claude.json"
        fix "Add mcpServers.${srv} to ~/.claude.json"
    fi
done

# Verify cloudflare MCP uses absolute path to mcp-remote, not npx
CF_CMD=$(python3 -c "
import json, sys
try:
    d = json.load(open('${CLAUDE_JSON}'))
    print(d.get('mcpServers', {}).get('cloudflare', {}).get('command', ''))
except Exception:
    pass
" 2>/dev/null)
if [[ "${CF_CMD}" == "npx" ]]; then
    warn "cloudflare MCP uses 'npx' — may pause for interactive install confirmation"
    fix "Set command to absolute mcp-remote path in ~/.claude.json (see reference_mcp_remote_tokens.md)"
elif [[ -n "${CF_CMD}" && "${CF_CMD}" != "npx" ]]; then
    if [[ -x "${CF_CMD}" ]]; then
        ok "cloudflare MCP command is absolute path and executable: ${CF_CMD}"
    else
        fail "cloudflare MCP command not executable: ${CF_CMD}"
        fix "Check mcp-remote is installed: npm install -g mcp-remote"
    fi
fi

# Functional test: run cf-mcp-refresh and confirm it obtains a fresh token
if [[ -x "${CF_REFRESH}" ]]; then
    CF_REFRESH_OUT=$("${CF_REFRESH}" 2>&1)
    CF_REFRESH_RC=$?
    if [[ $CF_REFRESH_RC -eq 0 ]] && echo "${CF_REFRESH_OUT}" | grep -q "✅"; then
        ok "cf-mcp-refresh — token refreshed successfully"
    elif echo "${CF_REFRESH_OUT}" | grep -qi "manual re-auth"; then
        fail "cloudflare MCP — no token cache or refresh_token missing; manual re-auth required"
        fix "Run in terminal: npx mcp-remote https://mcp.cloudflare.com/mcp  (complete browser auth, then Ctrl+C)"
    else
        warn "cf-mcp-refresh — unexpected output: ${CF_REFRESH_OUT}"
        fix "Check network access to https://mcp.cloudflare.com/token"
    fi
fi

# ── 15. Telegram notification channel ────────────────────────────────────────
hdr "15. Telegram notification channel"

TG_TOKEN=$(sops -d "${ANSIBLE_DIR}/group_vars/all.sops.yml" 2>/dev/null \
    | grep '^telegram_bot_token:' | awk '{print $2}')

if [[ -z "${TG_TOKEN}" ]]; then
    fail "Telegram bot token not found — SOPS decryption failed or key missing"
    fix "Verify: sops -d ansible/group_vars/all.sops.yml | grep telegram"
else
    TG_RESPONSE=$(curl -sf --max-time 5 \
        "https://api.telegram.org/bot${TG_TOKEN}/getMe" 2>/dev/null || true)
    if echo "${TG_RESPONSE}" | python3 -c \
        "import json,sys; d=json.load(sys.stdin); sys.exit(0 if d.get('ok') else 1)" 2>/dev/null; then
        BOT_NAME=$(echo "${TG_RESPONSE}" | python3 -c \
            "import json,sys; d=json.load(sys.stdin); print(d['result']['username'])" 2>/dev/null)
        ok "Telegram bot @${BOT_NAME} — token valid, API reachable"
    else
        fail "Telegram bot API call failed — token invalid or api.telegram.org unreachable"
        fix "Check token in ansible/group_vars/all.sops.yml and network access"
    fi
fi

paused_or_source "16–17. Cytoscape control plane, Chrome on lab sites" sync_check_lab_ui.sh

# ── 18. Colocated test suite (#663) ───────────────────────────────────────────
hdr "18. Colocated test suite"

# Session-start surfacing of the test-execution gate: a session must not start
# "green" while the colocated suite is red. The runner invokes every test_*.py
# as an executable (missing +x surfaces as failure). CI is the authoritative
# gate; this mirror catches local rot before work begins.
TEST_OUT="$(cd "${PROJ_ROOT}" && ./tools/run_tests.py 2>&1)"; TEST_RC=$?
TEST_SUMMARY="$(printf '%s\n' "${TEST_OUT}" | grep -E 'test files passed' | tail -1 | awk '{$1=$1};1')"
if [[ ${TEST_RC} -eq 0 ]]; then
    ok "Colocated tests — ${TEST_SUMMARY:-all green}"
else
    fail "Colocated tests RED — ${TEST_SUMMARY:-suite failing}"
    fix "Run ./tools/run_tests.py from project root and fix failures before starting work"
fi

# ── 19. Branch-base currency (#673) ───────────────────────────────────────────
hdr "19. Branch-base currency"

# S116 root cause: a sub-branch was cut off umbrella/v16-clean-run while it was
# 30 commits behind main; the divergence surfaced only live, mid-session. This
# surfaces each umbrella + the current branch's distance from origin/main AND its
# unmerged-commit count BEFORE any branch op. Severity split: WARN here (don't
# brick startup over branches behind main) — esacp-qa hard-blocks commits/merges
# on a base behind main at the moment it matters. behind ≠ obsolete: a branch's
# unmerged-commit count is the retire-safety signal. Source: tools/branch_currency.py.
CURR_OUT="$(cd "${PROJ_ROOT}" && ./tools/branch_currency.py 2>&1)"; CURR_RC=$?
printf '%s\n' "${CURR_OUT}"
if [[ ${CURR_RC} -eq 0 ]]; then
    ok "Branch bases current with origin/main"
else
    warn "Branches behind origin/main — see above (behind ≠ obsolete; read the unmerged-commit counts)"
    fix "Rebase before branching off a behind base; retire a branch only after assessing its unique commits + operator sign-off"
fi

# ── 20. Plan-substrate currency (#674) ────────────────────────────────────────
hdr "20. Plan-substrate currency"

# S116 root cause: the S115 plan asserted "branch off the umbrella", "register
# dev15_01" — already done on main by pickup. A plan reads true-now but is only
# true-when-written. plan_lint verifies the latest agenda's declared plan-check
# block (base branch currency + creates-host not already registered) against live
# state. WARN surface; no block ⇒ soft pass (legacy agendas).
PLAN_OUT="$(cd "${PROJ_ROOT}" && ./tools/plan_lint.py 2>&1)"; PLAN_RC=$?
printf '%s\n' "${PLAN_OUT}"
if [[ ${PLAN_RC} -eq 0 ]]; then
    ok "Plan-substrate assertions match live state"
else
    warn "Plan-substrate drift — the agenda's declared base/host no longer matches live state"
    fix "Re-ground the plan against live git + hosts_map before accepting the objective"
fi

# ── 21. Memory index load limits (#772) ───────────────────────────────────────
hdr "21. Memory index load limits"

# The loader keeps only the first 200 lines / ~24.4 KB of MEMORY.md and drops the
# rest silently (#771, and the 2026-12-06 byte trim). Fail = entries are being lost.
MEM_OUT="$(cd "${PROJ_ROOT}" && ./tools/memory_index_lint.py 2>&1)"; MEM_RC=$?
printf '%s\n' "${MEM_OUT}"
case ${MEM_RC} in
    0) ok "MEMORY.md within load limits" ;;
    2) warn "MEMORY.md near its load limit or has over-long lines"
       fix "Move dormant entries to INDEX_DORMANT.md; keep hooks one short line" ;;
    *) fail "MEMORY.md past its load limit — the tail of the index is not loaded"
       fix "Move dormant entries to INDEX_DORMANT.md (see #771)" ;;
esac

# ── Summary ───────────────────────────────────────────────────────────────────

echo ""
echo "═══════════════════════════════════════════════════════"
printf "  ✅ Passed: %-4s  ⚠️  Warnings: %-4s  ❌ Failed: %s\n" \
    "${PASS}" "${WARN}" "${FAIL}"
[[ ${PAUSED} -gt 0 ]] && echo "  ⏸  Paused: ${PAUSED} section group(s) — hypervisor_paused in hosts_map.yml"
echo "═══════════════════════════════════════════════════════"
echo ""

if [[ ${FAIL} -gt 0 ]]; then
    echo "❌  Fix all failures before starting work."
    exit 1
elif [[ ${WARN} -gt 0 ]]; then
    echo "⚠️   Warnings present — review before proceeding."
    exit 0
else
    echo "✅  Environment clean. Safe to start a new session."
    exit 0
fi
