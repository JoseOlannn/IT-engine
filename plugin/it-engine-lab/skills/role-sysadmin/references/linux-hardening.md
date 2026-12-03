# Linux hardening baseline

| Area | Control | Verify |
|---|---|---|
| Updates | unattended security updates (`unattended-upgrades`, `dnf-automatic`); reboot window defined | `apt list --upgradable`, `needs-restarting` |
| SSH | keys only, `PermitRootLogin no`, `PasswordAuthentication no`, `AllowGroups`, modern ciphers, idle timeout, fail2ban | `sshd -t`, `ss -tlnp | grep :22`, `fail2ban-client status sshd` |
| Users | named accounts, `sudo` rules scoped (`visudo`), no shared accounts, locked unused accounts, password policy | `visudo -c`, `lastlog`, `awk -F: '$3>=1000' /etc/passwd` |
| Firewall | default deny inbound; allow only required ports; egress restricted where feasible (ufw/nftables/firewalld) | `ufw status verbose` / `nft list ruleset` |
| Services | disable unneeded (`systemctl list-unit-files --state=enabled`), listen on localhost where possible | `ss -tulpn` |
| Filesystem | separate `/var`, `/tmp` with `noexec,nosuid` where possible; permissions on secrets `0600`; `umask 027` | `findmnt`, `find / -perm -4000` review |
| Time/Logs | chrony/systemd-timesyncd; journald persistent; auditd rules for auth/sudo/config | `timedatectl`, `auditctl -l` |
| Kernel/network | sysctl: no IP forwarding unless router, SYN cookies, rp_filter, ASLR | `sysctl -a | grep -E 'ip_forward|rp_filter'` |
| Malware/integrity | AIDE or similar for critical hosts; ClamAV where required | scheduled reports |
| Backups | config and data backed up off-host, encrypted, restore tested | restore drill log |

## sshd_config minimal
```
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
AllowGroups sshusers
MaxAuthTries 3
ClientAliveInterval 300
ClientAliveCountMax 2
X11Forwarding no
```

## Patching procedure
1. Snapshot/backup → 2. `apt update && apt list --upgradable` (review) → 3. apply in a window →
4. verify services and reboot if kernel/libc changed → 5. record versions in the runbook.

## Windows Server quick baseline
Defender + firewall on with explicit rules; RDP via NLA, no exposure to the internet; local
admin passwords via LAPS; GPO/MDM baselines (CIS); WSUS/Windows Update rings; PowerShell logging
on; SMBv1 off.

## macOS quick baseline
FileVault on; firewall on; SIP on; MDM profiles for updates and password policy; SSH only if
needed with keys; Homebrew packages pinned in a `Brewfile`.
