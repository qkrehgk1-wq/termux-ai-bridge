#!/usr/bin/env bash
# Isolated loopback integration test. Do not run as root.
set -euo pipefail
cd "$(dirname "$0")/.."
test "$(id -u)" -ne 0
sshd_bin="$(command -v sshd || true)"
sshd_bin="${sshd_bin:-/usr/sbin/sshd}"
test -x "$sshd_bin"
temp="$(mktemp -d)"
pid=
cleanup() {
    if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
    rm -rf -- "$temp"
}
trap cleanup EXIT
cp -- runner.py "$temp/"
ssh-keygen -q -t ed25519 -N '' -f "$temp/host_ed25519"
ssh-keygen -q -t ed25519 -N '' -f "$temp/client"
ssh-keygen -q -t ed25519 -N '' -f "$temp/unrelated"
{ printf 'restrict '; cat "$temp/client.pub"; } > "$temp/authorized_keys"
chmod 600 "$temp/authorized_keys"
port="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')"
python3 - "$temp" "$port" "$(id -un)" <<'PY'
from pathlib import Path
import setup
import sys
root, port, account = sys.argv[1:]
root = Path(root)
data = setup.config(root, Path(sys.executable), account, "127.0.0.1")
(root / "config").write_text(data.replace("Port 8023\n", f"Port {port}\n", 1))
fields = (root / "host_ed25519.pub").read_text().split()
(root / "known_hosts").write_text(f"[127.0.0.1]:{port} {fields[0]} {fields[1]}\n")
PY
"$sshd_bin" -t -f "$temp/config"
"$sshd_bin" -D -e -f "$temp/config" > "$temp/server.log" 2>&1 &
pid=$!
opts=(-F /dev/null -T -o BatchMode=yes -o IdentitiesOnly=yes -o IdentityAgent=none
      -o ConnectTimeout=2 -o StrictHostKeyChecking=yes -o "UserKnownHostsFile=$temp/known_hosts"
      -p "$port")
host="$(id -un)@127.0.0.1"
health=
for attempt in 1 2 3 4 5; do
    if health="$(ssh "${opts[@]}" -i "$temp/client" "$host" health 2>"$temp/client.log")"; then break; fi
    sleep 0.2
done
if [[ "$health" != '{"ok":true,"job":"health","result":{"status":"ok","version":"0.2.0"}}' ]]; then
    cat "$temp/client.log" "$temp/server.log" >&2
    exit 1
fi
ssh "${opts[@]}" -i "$temp/client" "$host" disk |
    python3 -c 'import json, sys; x=json.load(sys.stdin); assert x["ok"] and x["job"]=="disk"'
ssh "${opts[@]}" -i "$temp/client" "$host" uptime |
    python3 -c 'import json, sys; x=json.load(sys.stdin); assert x["ok"] and x["result"]["uptime_seconds"]>=0'
rc=0
rejected="$(ssh "${opts[@]}" -i "$temp/client" "$host" unknown)" || rc=$?
test "$rc" -eq 2
test "$rejected" = '{"ok": false, "error": "job_not_allowed"}'
rc=0
ssh "${opts[@]}" -i "$temp/unrelated" "$host" health 2>"$temp/unrelated.log" || rc=$?
test "$rc" -eq 255
grep -Fq 'Permission denied' "$temp/unrelated.log"
printf 'PASS: pinned host, three jobs, unknown request rejected, unrelated key denied\n'
