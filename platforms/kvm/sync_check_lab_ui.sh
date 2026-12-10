#!/usr/bin/env bash
# sync_check_lab_ui.sh — sourced by sync_check.sh; never run directly.
# Sections 16–17: Cytoscape control plane and Chrome on the lab sites.
# Skipped as a block while hosts_map.yml sets hypervisor_paused (ESACP#766).

# ── 16. Cytoscape prototype API ───────────────────────────────────────────────
hdr "16. Cytoscape prototype API"

HTTP_CODE=$(curl -s --max-time 3 http://localhost:8088/api/hosts \
    -o /dev/null -w "%{http_code}" 2>/dev/null; true)
[[ -z "${HTTP_CODE}" ]] && HTTP_CODE="000"
if [[ "${HTTP_CODE}" == "200" ]]; then
    ok "Cytoscape API (http://localhost:8088) — responding"
elif [[ "${HTTP_CODE}" == "000" ]]; then
    warn "Cytoscape API not running — start when doing control plane work"
    fix "uvicorn tools.api:app --port 8088 --reload  (from project root)"
else
    warn "Cytoscape API — HTTP ${HTTP_CODE} (unexpected)"
fi

# ── 17. Claude in Chrome — ERPNext site view ──────────────────────────────────
hdr "17. Claude in Chrome"

# Build expected ERPNext hostnames from hosts_map.yml
ERP_HOSTS=$(python3 - "${PROJ_ROOT}/hosts_map.yml" <<'PYEOF'
import yaml, sys
d = yaml.safe_load(open(sys.argv[1]))
zone_domains = d.get('zone_domains', {})
for name, h in d.get('groups', {}).get('kvm', {}).items():
    role = h.get('vm_role', '')
    if not role:
        continue
    groups = h.get('ansible_groups', [])
    zone = next((z for z in ('production', 'staging', 'development') if z in groups), 'development')
    domain = zone_domains.get(zone, zone_domains.get('development', 'iridium.blue'))
    print(f'{name}.{domain}')
PYEOF
)

# Check Chrome is running (extension connects to Claude Code — no debug port needed)
# Use pgrep -f to match against full command line — -x fails for names >15 chars (e.g. google-chrome)
if pgrep -f "google-chrome" &>/dev/null || pgrep -f "chromium-browser" &>/dev/null \
    || pgrep -f "/chrome$" &>/dev/null || pgrep -f "chromium" &>/dev/null; then
    CHROME_RUNNING=true
    ok "Chrome process is running"
else
    CHROME_RUNNING=false
    warn "Chrome is not running — Claude in Chrome unavailable"
    fix "Open Chrome, install the Claude extension, then launch via ./Cld.sh"
fi

if [[ "${CHROME_RUNNING}" == true ]]; then
    if [[ -n "${ERP_HOSTS}" ]]; then
        ERP_LIST=$(echo "${ERP_HOSTS}" | tr '\n' ' ')
        warn "Verify manually: Chrome should have a tab open on one of: ${ERP_LIST}"
        fix "After session starts, confirm via /mcp that claude-in-chrome tools are available"
    else
        warn "No ERPNext hosts in hosts_map.yml — nothing to view in Chrome"
    fi
fi
