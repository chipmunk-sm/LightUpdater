# AGENTS.md

Guide for coding agents and contributors working on LightUpdater.

## Rules

- Repository language is English: code, identifiers, UI strings, docs, commit messages.
- Comments in code only when nobody would understand the line otherwise, one line at most.
  Everything else goes into this file or the README.
- Commit messages are short. No co-author or attribution lines.
- Linux and Fedora only (dnf5, Flatpak, polkit, GTK 4). No portability layers.
- Python 3 standard library plus PyGObject and GTK 4. No libadwaita, no other dependencies.
- Do not commit or push unless the maintainer asks for it explicitly.

## Layout

```
src/lightupdater.py       the application, installed as /usr/bin/lightupdater
src/lightupdater-apply    root helper, installed as /usr/libexec/lightupdater/apply
data/                     menu entry, autostart entry, polkit action, icon
rpm/lightupdater.spec     Fedora package
.copr/Makefile            SRPM for Copr (make srpm)
```

## How it works

- `/etc/xdg/autostart/lightupdater.desktop` starts `lightupdater --autostart` 60 s after login.
  In this mode the program runs once per boot: `~/.local/state/lightupdater/boot_id` keeps the
  kernel boot id of the last run. It checks without a window, retries `CHECK_ATTEMPTS` times
  every `CHECK_DELAY` seconds while the network is not ready, and exits silently when there is
  nothing to update or every attempt failed.
- The menu entry starts `lightupdater` without arguments: the window opens at once and shows the
  result, also "up to date" and errors. A second start while one is running presents its window
  (`Gtk.Application` uniqueness, id `io.github.chipmunk_sm.LightUpdater`).
- Checks run as the user: `dnf check-upgrade --json` (the list is under `upgrades`; with `--json`
  dnf5 exits with 0 even when there are updates, so only the JSON counts) and
  `flatpak remote-ls --updates` for the system and the user installation. Installed versions come
  from `rpm -q`.
- Update runs `pkexec /usr/libexec/lightupdater/apply`, then `flatpak update -y --noninteractive`
  as the user. Output goes into the window. pkexec exit codes 126 and 127 mean the
  authorization was cancelled or refused; the remaining steps are skipped.
- The helper takes no arguments. It runs `dnf -y upgrade --refresh`, then every executable regular
  file in `/etc/lightupdater/post.d` in name order. The directory and each hook must be owned by
  root and not writable by group or others, symlinks are refused. A failed or refused hook makes
  the helper exit with 70 and the window says that a post-update check failed.
- The Reboot button appears after a successful dnf update that touched a package whose name
  starts with one of `REBOOT_PREFIXES`.

## Build and check

The development host may be Windows, builds are checked in Docker:

```bash
docker build -f Dockerfile.fedora --target rpm -o dist .
docker build -f Dockerfile.fedora -t lightupdater:fedora .
```

The spec runs `py_compile`, `sh -n` and `desktop-file-validate` in `%check`. Fedora packages are
built by Copr from `main` (SCM source, build method `make srpm`): `.copr/Makefile` packs
`git archive HEAD` into `Source0`. When `HEAD` is not the `v<version>` tag, the `Release` becomes
`0.<commit time>.git<hash>`, so snapshots sort before the release. Locally:
`make -f .copr/Makefile srpm outdir=/tmp/srpm` in a `fedora` container.

The window can be tried without a desktop with the GTK Broadway backend in a container
(`gtk4-broadwayd :5`, `GDK_BACKEND=broadway BROADWAY_DISPLAY=:5 lightupdater`, browser on port 8085).

## Versioning

`MAJOR.MINOR.PATCH`, equal in `src/lightupdater.py` (`VERSION`) and `rpm/lightupdater.spec`
(`Version`, first `%changelog` entry ending with `- x.y.z-1`, `Release: 1%{?dist}`).
`.github/scripts/check_version.py` fails when they disagree and when a pushed tag is not
`v` plus the version. Tags are annotated (`git tag -a vx.y.z -m "LightUpdater x.y.z"`), never moved.

GitHub Actions (`.github/workflows/build.yml`) runs `Image check`, `Version check` and
`Fedora build`; keep these job names stable. `Image check` fails when Markdown, HTML or SVG files
load content from outside the repository. Actions are pinned by commit SHA, Dependabot updates them.

## Memory

`memory/` is local and ignored by git. It keeps decisions with reasons and the backlog.
