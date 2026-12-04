#!/usr/bin/env python3
"""Create a dedicated SSH instance; never start it or edit normal SSH files."""
import argparse
import base64
import binascii
import ipaddress
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

NETWORKS = tuple(ipaddress.ip_network(value) for value in
                 ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10"))
KEY_HEADER = b"\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20"
KEY_SIZE = len(KEY_HEADER) + 32

def private_ipv4(value):
    try:
        addr = ipaddress.IPv4Address(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("enter one explicit private IPv4 address") from exc
    if not any(addr in net and addr not in (net.network_address, net.broadcast_address)
               for net in NETWORKS):
        raise argparse.ArgumentTypeError("use a private Wi-Fi or mesh VPN IPv4 address")
    return str(addr)

def public_key(path):
    with path.open("rb") as source:
        contents = source.read(4097)
    if len(contents) > 4096:
        raise ValueError("public key is too large")
    lines = contents.strip().splitlines()
    if len(lines) != 1:
        raise ValueError("expected one Ed25519 public key")
    fields = lines[0].split(maxsplit=2)
    if len(fields) < 2 or fields[0] != b"ssh-ed25519":
        raise ValueError("use the .pub file for one Ed25519 key, not a private key")
    wire = base64.b64decode(fields[1], validate=True)
    if len(wire) != KEY_SIZE or not wire.startswith(KEY_HEADER):
        raise ValueError("invalid Ed25519 public key")
    return "ssh-ed25519 " + base64.b64encode(wire).decode("ascii")

def safe_path(path):
    if not re.fullmatch(r"/[A-Za-z0-9_./-]+", str(path)) or ".." in path.parts:
        raise ValueError("installation paths must use standard Termux path characters")
    return str(path)

def config(root, python, account, address):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", account):
        raise ValueError("unsupported local account name")
    base = safe_path(root)
    interpreter = safe_path(python)
    return f"""Port 8023
ListenAddress {address}
AddressFamily inet
HostKey {base}/host_ed25519
PidFile {base}/sshd.pid
AuthorizedKeysFile {base}/authorized_keys
AllowUsers {account}
AuthenticationMethods publickey
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitEmptyPasswords no
PermitRootLogin no
PermitUserEnvironment no
PermitUserRC no
PermitTTY no
DisableForwarding yes
X11Forwarding no
MaxAuthTries 3
MaxSessions 1
MaxStartups 3:30:6
LoginGraceTime 15
ForceCommand {interpreter} -I {base}/runner.py
"""

class SetupFailure(Exception):
    def __init__(self, clean):
        self.clean = clean

def provision(root, data, key, tools):
    """Remove only this attempt's artifacts on a handled failure."""
    root.mkdir(mode=0o700)
    try:
        shutil.copyfile(Path(__file__).resolve().with_name("runner.py"), root / "runner.py")
        (root / "authorized_keys").write_text("restrict " + key + "\n", encoding="ascii")
        (root / "sshd_config").write_text(data, encoding="ascii")
        subprocess.run([tools["ssh-keygen"], "-q", "-t", "ed25519", "-N", "",
                        "-f", root / "host_ed25519"], check=True, timeout=15)
        subprocess.run([tools["sshd"], "-t", "-f", root / "sshd_config"], check=True, timeout=10)
        fingerprint = subprocess.check_output([tools["ssh-keygen"], "-lf", root / "host_ed25519.pub"],
                                              text=True, timeout=5)
    except (OSError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        for name in ("runner.py", "authorized_keys", "sshd_config", "host_ed25519", "host_ed25519.pub"):
            try:
                (root / name).unlink(missing_ok=True)
            except OSError:
                pass
        try:
            root.rmdir()
        except OSError:
            raise SetupFailure(clean=False) from exc
        raise SetupFailure(clean=True) from exc
    return fingerprint

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", type=private_ipv4, required=True)
    parser.add_argument("--public-key", type=Path, required=True)
    args = parser.parse_args()
    root = Path.home() / ".termux-ai-bridge"
    sshdir = Path(os.environ.get("PREFIX", "/nonexistent")) / "bin"
    tools = {name: sshdir / name for name in ("sshd", "ssh-keygen", "whoami")}
    if not all(path.is_file() for path in tools.values()):
        parser.error("run in Termux after installing openssh and coreutils")
    try:
        key = public_key(args.public_key)
        owner = subprocess.check_output([tools["whoami"]], text=True, timeout=5).strip()
        data = config(root, Path(sys.executable), owner, args.bind)
        os.umask(0o077)
        fingerprint = provision(root, data, key, tools)
    except FileExistsError:
        parser.error("전용 폴더가 이미 있습니다. 기존 설치는 덮어쓰지 않았습니다.")
    except SetupFailure as exc:
        if exc.clean:
            parser.exit(1, "설정에 실패했습니다. 새 파일을 정리했습니다. 오류를 확인한 뒤 다시 실행하세요.\n")
        parser.exit(1, "설정에 실패했습니다. 남은 폴더는 README의 복구 절차에 따라 확인하세요.\n")
    except (OSError, ValueError, binascii.Error, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    print("설정 완료. 서버는 시작되지 않았습니다. 호스트 키 지문:")
    print(fingerprint, end="")

if __name__ == "__main__":
    main()
