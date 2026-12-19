#!/bin/bash
# NetworkManager dispatcher: source-based policy routing on the controller.
# History: #112 (dual-NIC), #769 (guest NAT egress moved to the br0 cable).
#
# Install: sudo install -m 755 this file /etc/NetworkManager/dispatcher.d/10-policy-routing.sh
#
# - wlp89s0 / enp88s0: replies leave by the interface they arrived on.
# - br0: the libvirt NAT guest (192.168.122.0/24) runs its OWN NordVPN. A
#   priority-100 rule, ahead of NordVPN's rules, sends its traffic out br0
#   directly; through the host's nordlynx tunnel (MTU 1420) its full-size
#   packets would be dropped. No failover, on purpose: falling back to the
#   main table would bring back that MTU fault.
#   Table 210 also holds the guest subnet on virbr0, so replies from host
#   services (libvirt's dnsmasq) to the guest stay on the bridge.
#
# NM provides: $1=interface, $2=action, $IP4_ADDRESS_0="addr/prefix gateway"

IFACE="$1"
ACTION="$2"
case "$ACTION" in up|dhcp4-change) ;; *) exit 0 ;; esac

GATEWAY="192.168.1.254"
SUBNET="192.168.1.0/24"
GUEST_SUBNET="192.168.122.0/24"
GUEST_TABLE=210

case "$IFACE" in
    wlp89s0) TABLE="wifi" ;;
    enp88s0) TABLE="eth0rt" ;;
    br0)     TABLE="$GUEST_TABLE" ;;
    *) exit 0 ;;
esac

SRC="${IP4_ADDRESS_0%% *}"   # "192.168.1.81/24"
SRC="${SRC%%/*}"             # "192.168.1.81"
# NM fires "up" twice, the first time without IP env: skip it
[ -z "$SRC" ] && exit 0

# replace, not flush+add: flushing a table that does not exist yet (first run
# after boot) is an error; replace overwrites a changed src in place
ip route replace "$SUBNET" dev "$IFACE" src "$SRC" table "$TABLE"
ip route replace default via "$GATEWAY" dev "$IFACE" table "$TABLE"

if [ "$IFACE" != br0 ]; then
    ip rule show | grep -q "from $SRC lookup $TABLE" || ip rule add from "$SRC" table "$TABLE"
    logger -t policy-routing "$IFACE ($SRC) -> table $TABLE populated"
    exit 0
fi

# br0: guest egress. Remove the pre-#769 pin to the powerline, if present.
ip rule del from "$GUEST_SUBNET" table eth0rt priority 100 2>/dev/null
ip route del "$GUEST_SUBNET" table eth0rt 2>/dev/null
ip rule show | grep -q "from $GUEST_SUBNET lookup $GUEST_TABLE" \
    || ip rule add from "$GUEST_SUBNET" table "$GUEST_TABLE" priority 100
if ip link show virbr0 >/dev/null 2>&1; then
    ip route replace "$GUEST_SUBNET" dev virbr0 src 192.168.122.1 table "$GUEST_TABLE"
else
    # libvirt not up yet at boot: re-run with `nmcli device reapply br0`
    logger -t policy-routing "virbr0 absent; guest-local route NOT added to table $GUEST_TABLE"
fi
logger -t policy-routing "guest $GUEST_SUBNET -> br0 via table $GUEST_TABLE (VPN bypass)"
