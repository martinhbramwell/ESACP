#!/usr/bin/env bash
# sync_check_hypervisor.sh — sourced by sync_check.sh; never run directly.
# Sections 5–12: hypervisor, VMs, WireGuard, hub, lab sites, hub MCP.
# Skipped as a block while hosts_map.yml sets hypervisor_paused (ESACP#766).

remote_toshiba() { ssh -o ConnectTimeout=5 -o BatchMode=yes \
    "${HYPERVISOR_USER}@${HYPERVISOR_ALIAS}" "$@"; }

remote_hub() { ssh -o ConnectTimeout=5 -o BatchMode=yes \
    -o StrictHostKeyChecking=accept-new \
    -o ProxyJump="${HYPERVISOR_USER}@${HYPERVISOR_ALIAS}" \
    "${HUB_USER}@${HUB_VIRBR0_IP}" "$@"; }

# ── 5. toshiba reachability ───────────────────────────────────────────────────
hdr "5. toshiba reachability"

if remote_toshiba "echo ok" &>/dev/null; then
    ok "SSH to toshiba (${HYPERVISOR_ALIAS}) — connected"
    TOSHIBA_UP=true
else
    fail "Cannot SSH to toshiba — all downstream checks will be skipped"
    TOSHIBA_UP=false
fi

# ── 6. toshiba — LUKS disk + libvirt pool ─────────────────────────────────────
hdr "6. toshiba — disk + libvirt pool"

if [[ "${TOSHIBA_UP}" == true ]]; then
    remote_toshiba "mountpoint -q /mnt/esacp-disk" \
        && ok "/mnt/esacp-disk is mounted" \
        || { fail "/mnt/esacp-disk NOT mounted — all VM images are unavailable"
             fix "On toshiba: sudo cryptsetup luksOpen /dev/sdX esacp-disk && sudo mount /mnt/esacp-disk"
             fix "Or reboot toshiba and enter LUKS passphrase at prompt"; }

    remote_toshiba "virsh --connect qemu:///system pool-info esacp" &>/dev/null \
        && ok "libvirt pool 'esacp' is active" \
        || { fail "libvirt pool 'esacp' not active on toshiba"
             fix "On toshiba: virsh --connect qemu:///system pool-start esacp"; }
fi

# Dormant VMs — expected_state=off in hosts_map.yml. Sections 7, 9, 11
# downgrade ❌ to ⚠️ "dormant (expected off)" for these. Unsetting expected_state
# (or setting it to "on") restores failure-on-unreachable semantics.
DORMANT_VMS=$(python3 - "${PROJ_ROOT}/hosts_map.yml" <<'PYEOF'
import yaml, sys
d = yaml.safe_load(open(sys.argv[1]))
for name, h in d.get('groups', {}).get('kvm', {}).items():
    if str(h.get('expected_state', '')).lower() == 'off':
        print(name)
PYEOF
)

is_dormant() {
    local vm="$1"
    for d in ${DORMANT_VMS}; do
        [[ "${d}" == "${vm}" ]] && return 0
    done
    return 1
}

# ── 7. VMs on toshiba ─────────────────────────────────────────────────────────
hdr "7. VMs on toshiba"

if [[ "${TOSHIBA_UP}" == true ]]; then
    # ESACP_KVM_VMS already derived from hosts_map.yml via config.sh
    TOSHIBA_VMS="${ESACP_KVM_VMS}"
    for vm in ${TOSHIBA_VMS}; do
        STATE=$(remote_toshiba "virsh --connect qemu:///system domstate ${vm} 2>/dev/null" \
            | tr -d '\n' || echo "unknown")
        if is_dormant "${vm}"; then
            warn "VM '${vm}' — dormant (expected off), state: '${STATE}'"
        elif [[ "${STATE}" == "running" ]]; then
            ok "VM '${vm}' — running"
        elif [[ "${STATE}" == "shut off" ]]; then
            fail "VM '${vm}' — shut off"
            fix "On toshiba: virsh --connect qemu:///system start ${vm}"
        else
            warn "VM '${vm}' — state: '${STATE}'"
        fi
    done
fi

# ── 8. WireGuard — local interface + handshake ────────────────────────────────
hdr "8. WireGuard (Mighty wg0)"

if ip link show wg0 &>/dev/null; then
    WG_ADDR=$(ip -4 addr show wg0 2>/dev/null | awk '/inet /{print $2}')
    ok "wg0 is UP — address: ${WG_ADDR:-unknown}"
else
    fail "wg0 interface not found"
    fix "sudo wg-quick up wg0  OR  sudo systemctl start wg-quick@wg0"
fi

# Check recency of handshake (wg show dump gives Unix timestamps)
WG_DUMP=$(sudo -n wg show wg0 dump 2>/dev/null || true)
if [[ -n "${WG_DUMP}" ]]; then
    HS_TS=$(echo "${WG_DUMP}" | awk 'NR>1{print $5}' | head -1)
    NOW=$(date +%s)
    AGE=$(( NOW - HS_TS ))
    if [[ ${HS_TS} -eq 0 ]]; then
        warn "wg0: no handshake yet with hub"
        fix "Check toshiba iptables DNAT rule for UDP 51820 is still in place"
    elif [[ ${AGE} -lt 180 ]]; then
        ok "wg0: handshake with hub ${AGE}s ago (healthy)"
    elif [[ ${AGE} -lt 600 ]]; then
        warn "wg0: last handshake ${AGE}s ago — stale (expected <180s with keepalive=25s)"
        fix "Check toshiba iptables port-forward: sudo iptables -t nat -L PREROUTING -n"
    else
        fail "wg0: no handshake in ${AGE}s — WireGuard tunnel is down"
        fix "Check toshiba iptables port-forward and hub wg0 status"
    fi
else
    warn "Could not read wg0 dump (sudo may be required) — skipping handshake age check"
fi

# ── 9. WireGuard mesh — ping all peers ────────────────────────────────────────
hdr "9. WireGuard mesh"

WG_PEERS=$(python3 - "${PROJ_ROOT}/hosts_map.yml" <<'PYEOF'
import yaml, sys
d = yaml.safe_load(open(sys.argv[1]))
for name, h in d.get('groups', {}).get('kvm', {}).items():
    wg = h.get('wg_ip', '')
    if wg:
        print(f'{name}:{wg}')
PYEOF
)
for label_ip in ${WG_PEERS}; do
    label="${label_ip%%:*}"
    ip="${label_ip##*:}"
    if ping -c1 -W2 "${ip}" &>/dev/null; then
        ok "Ping ${label} (${ip}) — reachable"
    elif is_dormant "${label}"; then
        warn "Ping ${label} (${ip}) — dormant (expected off)"
    else
        fail "Ping ${label} (${ip}) — unreachable"
        fix "Check wg0 handshake and that ${label} VM is running on toshiba"
    fi
done

# ── 9b. WireGuard hub peer drift — hub live peers vs inventory spokes ───
hdr "9b. WireGuard hub peer drift"

# Count expected spokes from hosts_map.yml (all hosts with wg_role=spoke, any group)
EXPECTED_SPOKES=$(python3 - "${PROJ_ROOT}/hosts_map.yml" <<'PYEOF'
import yaml, sys
d = yaml.safe_load(open(sys.argv[1]))
seen = set()
for group_name, members in d.get('groups', {}).items():
    if not isinstance(members, dict):
        continue
    for name, h in members.items():
        if isinstance(h, dict) and h.get('wg_role') == 'spoke' and name not in seen:
            seen.add(name)
print(len(seen))
PYEOF
)

# Count live peers on hub
LIVE_PEERS=$(remote_hub "sudo wg show wg0 2>/dev/null | grep -c '^peer:'" 2>/dev/null || echo "0")

if [[ "${LIVE_PEERS}" -eq "${EXPECTED_SPOKES}" ]]; then
    ok "hub has ${LIVE_PEERS} WG peers — matches inventory (${EXPECTED_SPOKES} spokes)"
else
    fail "hub has ${LIVE_PEERS} WG peers — inventory expects ${EXPECTED_SPOKES} spokes"
    fix "Re-run: cd ansible && ansible-playbook -i inventory/kvm.yml site-kvm.yml --limit ${HUB_KEY} --tags wireguard"
fi

# ── 10. Observability stack — hub ───────────────────────────────────────
hdr "10. Observability stack (hub)"

WG_HUB=$(python3 - "${PROJ_ROOT}/hosts_map.yml" <<'PYEOF'
import yaml, sys
d = yaml.safe_load(open(sys.argv[1]))
for h in d.get('groups', {}).get('kvm', {}).values():
    if h.get('wg_role') == 'hub':
        print(h.get('wg_ip', ''))
        break
PYEOF
)

SACONSOLE_REACHABLE=false
if [[ -n "${WG_HUB}" ]] && ping -c1 -W2 "${WG_HUB}" &>/dev/null; then
    SACONSOLE_REACHABLE=true
fi

if [[ "${SACONSOLE_REACHABLE}" == true ]]; then
    OBS_CONTAINERS=$(remote_hub \
        "docker ps --format '{{.Names}}:{{.Status}}'" 2>/dev/null || true)

    for svc in prometheus grafana loki promtail alertmanager node_exporter cadvisor mcp-grafana; do
        ROW=$(echo "${OBS_CONTAINERS}" | grep "^${svc}:" || true)
        if [[ -z "${ROW}" ]]; then
            fail "hub: '${svc}' container not running"
            fix "SSH to hub and run: docker-compose -f /opt/observability/docker-compose.yml up -d ${svc}"
        elif echo "${ROW}" | grep -qi "unhealthy\|restarting\|exited"; then
            warn "hub: '${svc}' — $(echo "${ROW}" | cut -d: -f2-)"
        else
            ok "hub: '${svc}' — up"
        fi
    done
else
    warn "hub unreachable over WireGuard — skipping observability checks"
fi

# ── 11. ERPNext sites ─────────────────────────────────────────────────────────
hdr "11. ERPNext sites"

ERP_SITES=$(python3 - "${PROJ_ROOT}/hosts_map.yml" <<'PYEOF'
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
    print(f'{name}:https://{name}.{domain}')
PYEOF
)

if [[ -z "${ERP_SITES}" ]]; then
    warn "No ERPNext hosts found in hosts_map.yml (no hosts with vm_role set)"
else
    for label_url in ${ERP_SITES}; do
        label="${label_url%%:*}"
        url="${label_url#*:}"
        HTTP_CODE=$(curl -s --max-time 8 "${url}" -o /dev/null -w "%{http_code}" 2>/dev/null; true)
        [[ -z "${HTTP_CODE}" ]] && HTTP_CODE="000"
        if [[ "${HTTP_CODE}" =~ ^(200|301|302)$ ]]; then
            ok "ERPNext ${label} (${url}) — HTTP ${HTTP_CODE}"
        elif [[ "${HTTP_CODE}" == "000" ]] && is_dormant "${label}"; then
            warn "ERPNext ${label} (${url}) — dormant (expected off)"
        elif [[ "${HTTP_CODE}" == "000" ]]; then
            warn "ERPNext ${label} (${url}) — unreachable"
            fix "Check VM is running and nginx/bench are up on ${label}"
        else
            warn "ERPNext ${label} (${url}) — HTTP ${HTTP_CODE}"
        fi
    done
fi

# ── 12. MCP endpoints ─────────────────────────────────────────────────────────
hdr "12. MCP endpoints"

# Derived from settings.json — all SSE-type MCP servers are live infrastructure
SSE_ENDPOINTS=$(python3 - "${HOME}/.claude/settings.json" <<'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
for name, cfg in d.get('mcpServers', {}).items():
    if cfg.get('type') == 'sse':
        print(f'{name}:{cfg["url"]}')
PYEOF
)

for label_url in ${SSE_ENDPOINTS}; do
    label="${label_url%%:http*}"
    url="${label_url#*:http}"
    url="http${url}"

    # SSE endpoints keep the connection open — curl exits 28 (timeout) after
    # receiving the HTTP 200 header. Use '; true' to suppress the non-zero
    # exit without appending a fallback string to the captured HTTP code.
    HTTP_CODE=$(curl -s --max-time 5 "${url}" -o /dev/null -w "%{http_code}" 2>/dev/null; true)
    [[ -z "${HTTP_CODE}" ]] && HTTP_CODE="000"
    if [[ "${HTTP_CODE}" == "200" ]]; then
        ok "MCP ${label} — HTTP ${HTTP_CODE}"
    elif [[ "${HTTP_CODE}" == "000" ]]; then
        fail "MCP ${label} — unreachable (timeout/refused)"
        fix "Check that the container is running and network path is open"
    else
        warn "MCP ${label} — HTTP ${HTTP_CODE} (unexpected)"
    fi
done
