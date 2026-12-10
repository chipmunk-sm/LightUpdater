# Security Policy

## Supported versions

Only the latest release and the `main` branch receive security fixes.

## Reporting a vulnerability

Please do not open a public issue or pull request for a security problem.

Report it privately through GitHub:
[Report a vulnerability](https://github.com/chipmunk-sm/LightUpdater/security/advisories/new)
(Security tab, "Report a vulnerability").

Include the version or commit, the Fedora release, the steps to reproduce and what an attacker
gains. Please do not test against systems you do not own.

This is a project maintained in spare time. Expect an acknowledgement within 14 days. Confirmed
problems are fixed in `main` first, then in a release, and published as a GitHub security advisory.

## Scope

Of particular interest:

- the root helper `/usr/libexec/lightupdater/apply` started through `pkexec` and its polkit action;
- the post-update hooks in `/etc/lightupdater/post.d` and the ownership checks before they run;
- parsing of `dnf`, `rpm` and `flatpak` output;
- the per-user state file `~/.local/state/lightupdater/boot_id`.

Out of scope: problems that need root already, and the packages that dnf or Flatpak install.

## Contributions

The project does not accept outside code contributions. Security reports are welcome.
