import os
import re
import sys

VERSION = re.compile(r"^\d+\.\d+\.\d+$")
SPEC = "rpm/lightupdater.spec"
SOURCE = "src/lightupdater.py"


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def find(pattern, text, path, what, problems):
    match = re.search(pattern, text, re.M)
    if not match:
        problems.append(f"{path}: {what} not found")
        return None
    return match.groups()


def main():
    problems = []
    source = find(r'^VERSION = "([^"]+)"', read(SOURCE), SOURCE, "VERSION", problems)
    spec_text = read(SPEC)
    spec_version = find(r"^Version:\s*(\S+)", spec_text, SPEC, "Version", problems)
    spec_release = find(r"^Release:\s*([^%\s]+)", spec_text, SPEC, "Release", problems)
    spec_log = find(r"^%changelog\s*\n\*[^\n]*\s-\s*(\S+)-(\S+)\s*$", spec_text, SPEC,
                    "first %changelog entry", problems)
    if problems:
        return report(problems)

    version = source[0]
    if not VERSION.match(version):
        problems.append(f"{SOURCE}: version {version} is not MAJOR.MINOR.PATCH")
    for name, value in ((f"{SPEC} Version", spec_version[0]), (f"{SPEC} %changelog", spec_log[0])):
        if value != version:
            problems.append(f"{name}: {value}, {SOURCE}: {version}")
    if spec_log[1] != spec_release[0]:
        problems.append(f"{SPEC}: Release {spec_release[0]}, %changelog entry {spec_log[1]}")

    ref = os.environ.get("GITHUB_REF", "")
    if ref.startswith("refs/tags/"):
        tag = ref[len("refs/tags/"):]
        if tag != "v" + version:
            problems.append(f"tag {tag} does not match version {version} (expected v{version})")

    if problems:
        return report(problems)
    print(f"Version {version} (rpm {spec_version[0]}-{spec_release[0]})")
    return 0


def report(problems):
    for problem in problems:
        safe = problem.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::error::{safe}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
