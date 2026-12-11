# LightUpdater

[![build](https://github.com/chipmunk-sm/LightUpdater/actions/workflows/build.yml/badge.svg)](https://github.com/chipmunk-sm/LightUpdater/actions/workflows/build.yml)
[![Copr build status](https://copr.fedorainfracloud.org/coprs/chipmunk-sm/LightUpdater/package/lightupdater/status_image/last_build.png)](https://copr.fedorainfracloud.org/coprs/chipmunk-sm/LightUpdater/package/lightupdater/)

A small update checker for Fedora that does not stay in memory.

After login it waits a minute, checks dnf and Flatpak for updates once per boot and exits
silently when there is nothing to do. When updates exist it shows one window: the list of packages
with the installed and the new version, and two buttons, **Update** and **Close**.
It can also be started from the application menu at any time.

## Install

Fedora (45 and newer), packages built by
[Copr](https://copr.fedorainfracloud.org/coprs/chipmunk-sm/LightUpdater/) from `main`:

```bash
sudo dnf copr enable chipmunk-sm/LightUpdater
sudo dnf install lightupdater
```

If `dnf copr` is unknown, install the plugin first: `sudo dnf install dnf5-plugins`.

## Usage

- **At boot**: nothing to do. The check runs once per boot, 60 seconds after login. To turn it
  off, disable "LightUpdater" in the startup applications (GNOME Tweaks) or remove
  `/etc/xdg/autostart/lightupdater.desktop`.
- **From the menu**: "LightUpdater" opens the window at once and also reports "up to date" and
  check errors.
- **Update** asks for the administrator password (polkit), installs all dnf updates, runs the
  post-update hooks, then updates Flatpak applications. The output is shown in the window.
- **Reboot** appears when the kernel, firmware, the boot loader, glibc or systemd were updated.

## Post-update hooks

Executable files in `/etc/lightupdater/post.d` run as root after a successful dnf update, in name
order, with no arguments. Use them for local checks, for example that a custom initramfs module is
present for a new kernel. A hook that fails makes the window report "a post-update check failed";
its output stays visible.

The directory and every hook must be owned by root and not writable by group or others. Symlinks
and files that fail this check are skipped and reported.

## Build

```bash
docker build -f Dockerfile.fedora --target rpm -o dist .
```

The RPM is in `dist/`. Details for contributors are in [AGENTS.md](AGENTS.md).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).
