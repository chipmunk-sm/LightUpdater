#!/usr/bin/python3 -sP
import collections
import json
import os
import shutil
import subprocess
import sys
import threading
import time

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

VERSION = "0.1.0"
APP_ID = "io.github.chipmunk_sm.LightUpdater"
APPLY = "/usr/libexec/lightupdater/apply"
HOOK_FAILED = 70
AUTH_FAILED = (126, 127)
REBOOT_PREFIXES = ("kernel", "linux-firmware", "shim-", "grub2-", "glibc", "systemd", "dbus")
CHECK_ATTEMPTS = 10
CHECK_DELAY = 30

Update = collections.namedtuple("Update", "source name current new origin")


class CheckError(Exception):
    pass


def run(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=900)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CheckError(f"{argv[0]}: {error}") from error


def installed_versions(packages):
    if not packages:
        return {}
    keys = [f"{p['name']}.{p['arch']}" for p in packages]
    result = run(["rpm", "-q", "--qf", "%{NAME}.%{ARCH}\t%{EVR}\n"] + keys)
    versions = {}
    for line in result.stdout.splitlines():
        key, _, evr = line.partition("\t")
        if evr:
            versions[key] = evr
    return versions


def dnf_updates():
    result = run(["dnf", "check-upgrade", "--json", "--quiet"])
    if result.returncode not in (0, 100):
        raise CheckError(result.stderr.strip() or f"dnf exit code {result.returncode}")
    if not result.stdout.strip():
        return []
    try:
        packages = json.loads(result.stdout).get("upgrades", [])
        packages = [p for p in packages if p["name"] and p["arch"] and p["evr"]]
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise CheckError(f"unexpected dnf output: {error}") from error
    versions = installed_versions(packages)
    return [Update("dnf", p["name"], versions.get(f"{p['name']}.{p['arch']}", ""), p["evr"], p.get("repository", ""))
            for p in packages]


def flatpak_updates():
    if not shutil.which("flatpak"):
        return []
    updates = []
    for scope in ("--system", "--user"):
        result = run(["flatpak", "remote-ls", scope, "--updates", "--columns=application,branch,origin"])
        if result.returncode != 0:
            raise CheckError(result.stderr.strip() or f"flatpak exit code {result.returncode}")
        for line in result.stdout.splitlines():
            fields = line.split("\t")
            if len(fields) == 3:
                updates.append(Update("flatpak", fields[0], "", fields[1], f"{fields[2]}, {scope[2:]}"))
    return updates


def find_updates(attempts):
    error = None
    for attempt in range(attempts):
        try:
            return dnf_updates() + flatpak_updates(), None
        except CheckError as failure:
            error = str(failure)
        if attempt + 1 < attempts:
            time.sleep(CHECK_DELAY)
    return [], error


def needs_reboot(updates):
    return any(u.source == "dnf" and u.name.startswith(REBOOT_PREFIXES) for u in updates)


def format_updates(updates):
    width = max(len(u.name) for u in updates)
    lines = []
    for u in sorted(updates, key=lambda u: (u.source, u.name)):
        change = f"{u.current} → {u.new}" if u.current else u.new
        lines.append(f"{u.source:<8} {u.name:<{width}}  {change}  [{u.origin}]")
    return "\n".join(lines)


def boot_id():
    try:
        with open("/proc/sys/kernel/random/boot_id", encoding="ascii") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def first_run_this_boot():
    current = boot_id()
    path = os.path.join(GLib.get_user_state_dir(), "lightupdater", "boot_id")
    try:
        with open(path, encoding="ascii") as handle:
            if current and handle.read().strip() == current:
                return False
    except OSError:
        pass
    try:
        os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
        with open(path, "w", encoding="ascii") as handle:
            handle.write(current + "\n")
    except OSError:
        pass
    return True


def step_result(name, code):
    if code == 0:
        return None
    if name == "dnf" and code in AUTH_FAILED:
        return "authorization was cancelled"
    if name == "dnf" and code == HOOK_FAILED:
        return "a post-update check failed"
    return f"{name} exited with code {code}"


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="LightUpdater")
        self.set_default_size(760, 480)
        self.updates = []
        self.busy = False

        self.heading = Gtk.Label(xalign=0)
        self.heading.add_css_class("title-3")
        self.text = Gtk.TextView(editable=False, cursor_visible=False, monospace=True)
        self.end_mark = self.text.get_buffer().create_mark(None, self.text.get_buffer().get_end_iter(), False)
        scroll = Gtk.ScrolledWindow(vexpand=True, child=self.text)

        self.reboot_button = Gtk.Button(label="Reboot", visible=False)
        self.reboot_button.add_css_class("destructive-action")
        self.reboot_button.connect("clicked", self.on_reboot)
        self.update_button = Gtk.Button(label="Update", visible=False)
        self.update_button.add_css_class("suggested-action")
        self.update_button.connect("clicked", self.on_update)
        self.close_button = Gtk.Button(label="Close")
        self.close_button.connect("clicked", lambda _button: self.close())
        buttons = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        for button in (self.reboot_button, self.update_button, self.close_button):
            buttons.append(button)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                      margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
        box.append(self.heading)
        box.append(scroll)
        box.append(buttons)
        self.set_child(box)
        self.connect("close-request", lambda _window: self.busy)

    def set_text(self, text):
        self.text.get_buffer().set_text(text)

    def append(self, line):
        buffer = self.text.get_buffer()
        buffer.insert(buffer.get_end_iter(), line)
        self.text.scroll_mark_onscreen(self.end_mark)
        return False

    def show_checking(self):
        self.heading.set_label("Checking for updates…")
        self.update_button.set_visible(False)

    def show_result(self, updates, error):
        self.updates = updates
        if error:
            self.heading.set_label("Could not check for updates")
            self.set_text(error)
        elif updates:
            self.heading.set_label(f"{len(updates)} updates available")
            self.set_text(format_updates(updates))
            self.update_button.set_visible(True)
        else:
            self.heading.set_label("The system is up to date")
            self.set_text("")

    def on_update(self, _button):
        steps = []
        if any(u.source == "dnf" for u in self.updates):
            steps.append(("dnf", ["pkexec", APPLY]))
        if any(u.source == "flatpak" for u in self.updates):
            steps.append(("flatpak", ["flatpak", "update", "-y", "--noninteractive"]))
        self.busy = True
        self.update_button.set_visible(False)
        self.close_button.set_sensitive(False)
        self.heading.set_label("Installing updates…")
        self.set_text("")
        threading.Thread(target=self.run_steps, args=(steps,), daemon=True).start()

    def run_steps(self, steps):
        problems = []
        for name, argv in steps:
            GLib.idle_add(self.append, f"$ {' '.join(argv)}\n")
            try:
                process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                           stdin=subprocess.DEVNULL, text=True, errors="replace")
                for line in process.stdout:
                    GLib.idle_add(self.append, line)
                code = process.wait()
            except OSError as error:
                GLib.idle_add(self.append, f"{error}\n")
                code = 1
            problem = step_result(name, code)
            if problem:
                problems.append(problem)
                if name == "dnf" and code in AUTH_FAILED:
                    break
        GLib.idle_add(self.finish, problems)

    def finish(self, problems):
        self.busy = False
        self.close_button.set_sensitive(True)
        if problems:
            self.heading.set_label("Update failed: " + "; ".join(problems))
        else:
            self.heading.set_label("Updates installed")
            self.reboot_button.set_visible(needs_reboot(self.updates))
        return False

    def on_reboot(self, _button):
        subprocess.Popen(["systemctl", "reboot"])


class App(Gtk.Application):
    def __init__(self, autostart):
        super().__init__(application_id=APP_ID)
        self.autostart = autostart
        self.window = None
        self.checking = False
        self.held = False
        self.result = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        if self.autostart and not self.checking and self.result is None:
            self.hold()
            self.held = True
            self.start_check(CHECK_ATTEMPTS)
            return
        self.open_window()
        if self.checking:
            self.window.show_checking()
        else:
            self.start_check(1)

    def open_window(self):
        self.window = Window(self)
        self.window.connect("destroy", lambda _window: setattr(self, "window", None))
        self.window.present()

    def start_check(self, attempts):
        self.checking = True
        if self.window:
            self.window.show_checking()
        threading.Thread(target=lambda: GLib.idle_add(self.on_checked, *find_updates(attempts)),
                         daemon=True).start()

    def on_checked(self, updates, error):
        self.checking = False
        self.result = (updates, error)
        if self.window:
            self.window.show_result(updates, error)
        elif updates:
            self.open_window()
            self.window.show_result(updates, error)
        if self.held:
            self.held = False
            self.release()
        return False


def main(argv):
    args = argv[1:]
    if "--version" in args:
        print(f"lightupdater {VERSION}")
        return 0
    if any(a != "--autostart" for a in args):
        print("usage: lightupdater [--autostart] [--version]", file=sys.stderr)
        return 2
    autostart = "--autostart" in args
    if autostart and not first_run_this_boot():
        return 0
    return App(autostart).run([argv[0]])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
