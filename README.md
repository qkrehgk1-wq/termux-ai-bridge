# Termux AI Bridge

Turn a spare Android phone into a **private, read-only job runner** for an assistant you operate. The assistant calls one of two named jobs over OpenSSH; the phone returns small JSON results. No Python dependencies, bearer tokens, public tunnels, arbitrary shell, or trading integrations.

| Job | Result |
| --- | --- |
| `health` | Runner version and availability |
| `disk` | Total and available bytes on the runner's private volume |

**Status:** 0.1.0 developer preview. See [verification](VERIFICATION.md) for what was and was not tested. No guarantee of always-on Android operation.

## 1. Prepare your trusted devices

Use a current [Termux release from the official project](https://github.com/termux/termux-app#installation). Use a trusted local Wi-Fi network or a private mesh VPN with narrowly scoped access. The assistant's host must already be able to reach the phone on that network. This does not connect a hosted ChatGPT instance, AutoGPT, or Claude by itself.

On your assistant's workstation, generate a **dedicated** Ed25519 key outside this repository:

```sh
ssh-keygen -t ed25519 -f ~/.ssh/termux-bridge-ed25519 -C termux-bridge
```

Keep the private key on the workstation. Transfer just the `.pub` file to a location Termux can read over a trusted path, then move it to Termux's home as `client.pub`. Prefer a passphrase and a local SSH agent if the workstation supports one.

## 2. Configure and run in Termux

From this repository's directory in Termux:

```sh
pkg update
pkg install python openssh coreutils
python setup.py --bind 192.168.1.50 --public-key "$HOME/client.pub"
whoami
sshd -D -e -f "$HOME/.termux-ai-bridge/sshd_config"
```

Replace the example IP with the phone's **own** private Wi-Fi or VPN address. Setup validates SSH configuration without starting a service. It creates an isolated configuration and host key, and will not overwrite an existing bridge or touch the standard SSH configuration. Setup prints the fingerprint. Stop the foreground service with Ctrl+C. No auto-start, public relay, or port forwarding; never expose port 8023 via a public router rule.

## 3. Run a job from your workstation

In your SSH client's first connection prompt, compare the displayed Ed25519 host-key fingerprint against the fingerprint shown on the phone before accepting. Never disable host-key checking. Replace `TERMUX_USER` with the value from `whoami`.

```sh
ssh -T -o IdentitiesOnly=yes -o ConnectTimeout=5 -i ~/.ssh/termux-bridge-ed25519 -p 8023 TERMUX_USER@192.168.1.50 health
```

Expected output: `{"ok":true,"job":"health","result":{"status":"ok","version":"0.1.0"}}`. Then replace `health` with `disk` for a capacity check. Automation should use a dedicated SSH client configuration, enable `BatchMode` and `StrictHostKeyChecking` after fingerprint enrollment, and enforce a caller-side deadline. Expose two typed tools to an agent (e.g. `bridge_health()` and `bridge_disk()`), not an SSH tool accepting a command, host, or file path from model output. An agent integration is not included.

## Operations and limits

- This service uses its own host key. Store neither private key, live configuration, device names, real IPs, nor logs in Git.
- Stop the foreground instance and remove its dedicated authorized key if the client key is lost. Restart only after provisioning a replacement dedicated key. Stop before changing network or bind address.
- The dispatcher compares the exact request with an explicit list; arguments and unknown names are rejected. There is no dynamic job/config loader. New jobs require reviewed code changes and a new validation run.
- OpenSSH enforces public-key authentication, a forced command, and disabled terminal/forwarding. This is not a sandbox for other Termux processes, a defense against device compromise or an assurance against denial of service. Keep the port restricted to a trusted network.
- No storage or Android permissions are requested by the runner. No access to files by client-supplied path, shell, upload, payment, or device-management jobs. Phone sleep and Android process limits can still interrupt service.
- Migrating from a public HTTP version? Stop the old runner and tunnel first. Rotate any exposed or reused token, and remove it from Git history as appropriate. The projects are intentionally incompatible.

## Tests

`python -m unittest discover -s tests -v`. Read the [security policy](SECURITY.md) before reporting an issue. License: [0BSD](LICENSE).
