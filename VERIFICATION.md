# 0.1.0 release review

**Original:** do not publish or run. It accepted shell strings over HTTP and forwarded the service through a public relay with a built-in example credential. The risks are access with the Termux user's permissions, credential reuse, and unbounded bodies / output capture. Cosmetic changes to the token do not address the interface's privilege.

**Replacement:** publishable as an experimental private-network tool, not as an audited security product or a production-ready service. The pilot scope is health and disk, no arbitrary command or remote file access. There are no external Python dependencies.

- Linux, Python 3.12: 10 unit tests passed.
- Linux, OpenSSH: configuration validation and localhost end-to-end smoke passed. Verified pinned host key, both jobs, unknown-job rejection and rejection of a different client key.
- Not yet tested on a physical Android phone, via private VPN, with sleep/battery restrictions, or from a specific AI product. Before regular use, repeat both accepted jobs plus invalid-job and unknown-key checks on the target device, reboot, and check foreground session behavior. Do not claim unattended 24/7 availability.
- New release content was built from scratch. No trading, personal file, real keys, remote account, log, or connection settings were imported.
