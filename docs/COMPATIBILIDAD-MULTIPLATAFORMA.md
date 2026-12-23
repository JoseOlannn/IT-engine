# Compatibilidad Multiplataforma y Multi-Distro Linux (`v8.2.0`)

IT Engine Lab está implementado al **100% con la biblioteca estándar de Python 3.11+ (`dependencies = []`)**: no requiere `glibc`, `systemd`, módulos nativos C ni un gestor de paquetes específico.

---

## 1. Matriz de Compatibilidad (Estado Real)

| Plataforma / Familia | Arquitecturas | Estado | Evidencia |
|---|---|---|---|
| **Windows 10 / 11** | `x86_64` | **Verificado localmente** | `286/286` pruebas, `11/11` evals, `14/14` `--check`, `80/80 A+`, Win32 Job Object y clipboard `win32` |
| **Linux — Debian** (Debian, Ubuntu, Mint, Pop!_OS) | `x86_64`, `arm64` | **Configurado en CI + unit fixtures** | `ci.yml` (`ubuntu-latest` + `python:3.12-slim-bookworm`) + Bloque #29 |
| **Linux — Red Hat** (Fedora, RHEL, Rocky, AlmaLinux) | `x86_64`, `arm64` | **Configurado en CI + unit fixtures** | `ci.yml` (`fedora:41`) + Bloque #29 |
| **Linux — Arch** (Arch, Manjaro, EndeavourOS) | `x86_64` | **Configurado en CI + unit fixtures** | `ci.yml` (`archlinux:base`) + Bloque #29 |
| **Linux — SUSE** (openSUSE Leap, Tumbleweed, SLES) | `x86_64`, `arm64` | **Configurado en CI + unit fixtures** | `ci.yml` (`opensuse/leap:15.6`, `python311`) + Bloque #29 |
| **Linux — Alpine (`musl`, BusyBox `ash`, sin `systemd`)** | `x86_64`, `arm64` | **Configurado en CI + unit fixtures** | `ci.yml` (`python:3.12-alpine`) + Bloque #29 |
| **macOS** (Apple Silicon / Intel) | `arm64`, `x86_64` | **Configurado en CI + unit fixtures** | `ci.yml` (`macos-latest`, `pbcopy`) + Bloque #29 |
| **Linux — NixOS / Gentoo / Independientes** | `x86_64`, `arm64` | **Soportado por diseño stdlib** | Clasificados en `detect_platform_profile()`, sin pruebas en contenedor aún |

> **Transparencia (Art. I):** Los contenedores Linux y runners macOS aún **no** se ejecutaron localmente en este host Windows porque el daemon de Docker Desktop está detenido y WSL no está instalado. La validación real en esas familias ocurre al dispararse [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) en GitHub Actions.

---

## 2. Entornos Gráficos, Headless y Clipboard

- **Detección automática (`it-engine platform [--json]` / `--preflight`):** inspecciona `/etc/os-release`, `libc` (`glibc`/`musl`/`win32`/`darwin`), `init` (`systemd`/`non-systemd`), escritorio (`gnome`, `kde`, `xfce`, `hyprland`, `sway`, `wayland`, `x11`, `headless`), arquitectura (`x86_64`/`arm64`) y backend de portapapeles.
- **Sesiones sin entorno gráfico (SSH/CI/contenedores):** `office --serve --open` y el renderizado estático con `--open` no invocan `webbrowser.open()` cuando faltan `DISPLAY` y `WAYLAND_DISPLAY`; imprimen la URL local para abrirla manualmente o vía port-forward.
- **Utilidades opcionales de portapapeles:**
  - Wayland (GNOME/KDE/Hyprland/Sway): `wl-copy` (`wl-clipboard`).
  - X11 (XFCE/GNOME/KDE): `xclip` o `xsel`.
  - macOS: `pbcopy` (incluido en el sistema).
  - Windows: API Win32 nativa (fallback `clip.exe`).

---

## 3. Ciclo de Vida CLI Portable

```sh
# Preflight y perfil detectado
python3 scripts/install_antigravity.py --preflight
python3 scripts/harness_cli.py platform --json

# Instalar shim global POSIX (respeta $XDG_BIN_HOME o ~/.local/bin)
python3 scripts/install_antigravity.py --install-cli

# Instalar en otro repositorio / actualizar / reparar / desinstalar
python3 scripts/install_antigravity.py --into /ruta/al/repo --profile lean
python3 scripts/harness_cli.py upgrade /ruta/al/repo --apply
python3 scripts/install_antigravity.py --repair
python3 scripts/install_antigravity.py --uninstall-cli
```

- El shim POSIX usa `#!/bin/sh` estricto (compatible con `dash`, `ash`/BusyBox y `bash`), finales de línea **LF**, `chmod 0755`, y termina con código `127` si no encuentra `python3` ni `python`.

---

## 4. Limitaciones Conocidas

1. **Verificación de contenedores pendiente en CI:** Debian, Fedora, Arch, openSUSE, Alpine y macOS están cubiertos en `ci.yml` y por unit fixtures, pero no se ejecutaron aún en runners Linux/macOS desde este host (Docker Desktop detenido, WSL ausente).
2. **AWS Bedrock SigV4:** el cliente HTTP stdlib reporta explícitamente `unsupported_protocol` para `aws_bedrock` porque requiere firma SigV4 / AWS SDK.
3. **Rebuild completo desde upstream:** `scripts/build_antigravity_harness.py` requiere el clon externo `it-engine-lab/` (excluido por `.gitignore`). El paquete distribuido y el ZIP sí son autónomos para uso e instalación (`--into` y `--ide-into` soportan layout plugin ZIP desde Fase 4C).
4. **Deuda `P2` registrada:** 26 llamadas `write_text()` fuera del conjunto crítico P1 pendientes de normalización `newline="\n"`.

*(Los dos pendientes operativos de Fase 3 — `.gitignore` en `upgrade --apply` y `--into` desde ZIP de plugin — quedaron **resueltos y probados** en Fase 4C.)*
