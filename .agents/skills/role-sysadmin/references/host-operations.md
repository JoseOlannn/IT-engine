# Host operations reference

## Inspect first (read-only)
```
uname -a; cat /etc/os-release; uptime; free -m; df -h; lsblk; ip a; ss -tulpn
systemctl --failed; systemctl list-units --type=service --state=running
journalctl -p err -b --no-pager | tail -50
dpkg -l | grep -i <pkg>  |  rpm -qa | grep -i <pkg>
```

## Services (systemd)
- Unit files in `/etc/systemd/system/<svc>.service`; overrides in `<svc>.service.d/override.conf`
  (never edit vendor units); `systemctl daemon-reload` after changes; `systemctl enable --now`.
- Environment via `EnvironmentFile=` with `0600` permissions; `Restart=on-failure`,
  `LimitNOFILE` as needed; logs via `journalctl -u <svc> -f`.
- Timers instead of cron for new scheduled jobs when systemd is present; cron entries documented.

## Storage and backups
- LVM or cloud disks resized online where possible; `fstab` by UUID; `noatime` for data disks.
- Backups: `restic`/`borg` to object storage with encryption and retention; database dumps with
  the native tool (`pg_dump`, `mysqldump`); test a restore to a scratch location monthly.
- Disk pressure alerts at 80 %; log rotation (`logrotate`/journald limits) configured.

## Networking
- `nmcli`/`netplan` for persistent config; DNS set explicitly; `ss`, `tcpdump -nn -i any port X`,
  `traceroute`, `dig` for diagnosis; document every firewall rule with its purpose.

## Broken packages and services (patterns)
| Symptom | Approach |
|---|---|
| `dpkg` interrupted / held packages | `dpkg --configure -a`, `apt -f install`, inspect `/var/lib/dpkg/status`, hold/unhold explicitly |
| service fails to start | `systemctl status`, `journalctl -xeu <svc>`, config test command, permissions/ports in use |
| disk full | `du -xh --max-depth=1 /` iteratively, journald/logs/docker images cleanup (ask before deleting) |
| high load | `top`/`htop`, `iostat`, `pidstat`, identify runaway process, check cron/timers |
| cannot reach host | console access, firewall rules, interface state, routes |

## MicroK8s / k3s on a host
- Install pinned channel (`snap install microk8s --classic --channel=1.xx/stable`); add user to
  the `microk8s` group; `microk8s status --wait-ready`.
- Enable only needed add-ons (`dns`, `storage`/`hostpath-storage`, `ingress`, `metrics-server`,
  `observability` when required); record versions.
- Resource limits: reserve CPU/memory for the host; watch for throttling on small boards
  (Raspberry Pi: cooling, governor, swap off for k8s).
- Backups: `microk8s dbctl backup` (dqlite) / k3s etcd snapshots; manifests in git.
- Monitoring/observability installs follow the `role-sre` references; expose dashboards on the
  LAN only, behind auth.

## Manual template (per executed procedure)
Purpose → prerequisites → numbered steps (command + expected output) → verification →
troubleshooting (symptom/cause/fix) → rollback. Generated with the `runbook` skill from the
audit log.
