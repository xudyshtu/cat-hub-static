#!/usr/bin/env bash
# Allow the static preview through the active interface's firewall zone until reload/reboot.
set -euo pipefail
if [[ $EUID -ne 0 ]]; then
    echo 'Run: sudo bash open_preview_port.sh' >&2
    exit 1
fi
interface=${1:-enp2s0}
zone=$(firewall-cmd --get-zone-of-interface="$interface")
if [[ -z "$zone" || "$zone" == 'no zone' ]]; then
    zone=$(firewall-cmd --get-default-zone)
fi
firewall-cmd --zone="$zone" --add-port=5001/tcp
printf 'Static preview: http://SERVER_IP:5001/cat-hub/ (runtime rule, zone %s)\n' "$zone"
