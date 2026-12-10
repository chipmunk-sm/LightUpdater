Name:           lightupdater
Version:        0.1.0
Release:        1%{?dist}
Summary:        Checks for dnf and Flatpak updates once per boot

License:        GPL-3.0-or-later
URL:            https://github.com/chipmunk-sm/LightUpdater
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  python3
BuildRequires:  desktop-file-utils
BuildRequires:  polkit
Requires:       python3
Requires:       python3-gobject
Requires:       gtk4
Requires:       polkit
Requires:       dnf5
Requires:       rpm
Requires:       findutils
Requires:       hicolor-icon-theme
Recommends:     flatpak

%description
LightUpdater starts once after login on every boot, checks dnf and Flatpak
for updates and quits silently when there are none. Otherwise it shows the
list with Update and Close buttons. Updates are installed through pkexec,
then root-owned hooks in /etc/lightupdater/post.d run.

%prep
%autosetup

%build

%install
install -Dpm0755 src/lightupdater.py %{buildroot}%{_bindir}/lightupdater
install -Dpm0755 src/lightupdater-apply %{buildroot}%{_libexecdir}/lightupdater/apply
install -Dpm0644 data/io.github.chipmunk_sm.LightUpdater.desktop %{buildroot}%{_datadir}/applications/io.github.chipmunk_sm.LightUpdater.desktop
install -Dpm0644 data/lightupdater-autostart.desktop %{buildroot}%{_sysconfdir}/xdg/autostart/lightupdater.desktop
install -Dpm0644 data/io.github.chipmunk_sm.LightUpdater.policy %{buildroot}%{_datadir}/polkit-1/actions/io.github.chipmunk_sm.LightUpdater.policy
install -Dpm0644 data/lightupdater.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/lightupdater.svg
install -dm0755 %{buildroot}%{_sysconfdir}/lightupdater/post.d

%check
python3 -m py_compile src/lightupdater.py
sh -n src/lightupdater-apply
desktop-file-validate %{buildroot}%{_datadir}/applications/io.github.chipmunk_sm.LightUpdater.desktop
desktop-file-validate %{buildroot}%{_sysconfdir}/xdg/autostart/lightupdater.desktop

%files
%license LICENSE
%doc README.md
%{_bindir}/lightupdater
%dir %{_libexecdir}/lightupdater
%{_libexecdir}/lightupdater/apply
%{_datadir}/applications/io.github.chipmunk_sm.LightUpdater.desktop
%config(noreplace) %{_sysconfdir}/xdg/autostart/lightupdater.desktop
%dir %{_sysconfdir}/lightupdater
%dir %{_sysconfdir}/lightupdater/post.d
%{_datadir}/polkit-1/actions/io.github.chipmunk_sm.LightUpdater.policy
%{_datadir}/icons/hicolor/scalable/apps/lightupdater.svg

%changelog
* Thu Dec 10 2026 chipmunk.sm <29524958+chipmunk-sm@users.noreply.github.com> - 0.1.0-1
- First version: check once per boot, update list, pkexec helper, post-update hooks
