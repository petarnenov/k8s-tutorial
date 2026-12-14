import re
import subprocess
import sys


VERSION_TAG = re.compile(r"v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
TITLE = re.compile(r"(feat|fix|perf|docs|refactor|test|build|ci|chore|style|revert)(?:\([^)]+\))?(!)?: \S")


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def change_type(title):
    match = TITLE.match(title)
    if not match:
        raise SystemExit(f"Use a Conventional Commit title, e.g. 'fix: handle timeout': {title}")
    kind, breaking = match.groups()
    if breaking:
        return 2
    return int(kind == "feat")


def next_version():
    history = git("rev-list", "--first-parent", "HEAD").splitlines()
    tag_records = git(
        "for-each-ref", "--format=%(refname:strip=2) %(objectname) %(*objectname)", "refs/tags"
    )
    versions_by_commit = {}
    for record in tag_records.splitlines():
        name, *objects = record.split()
        match = VERSION_TAG.fullmatch(name)
        if match:
            versions_by_commit.setdefault(objects[-1], []).append(tuple(map(int, match.groups())))

    base = (1, 0, 1)
    unversioned = []
    for commit in history:
        if commit in versions_by_commit:
            base = max(versions_by_commit[commit])
            break
        unversioned.append(commit)

    major, minor, patch = base
    if unversioned:
        bump = max(change_type(git("show", "-s", "--format=%s", commit)) for commit in unversioned)
        if bump == 2:
            major, minor, patch = major + 1, 0, 0
        elif bump == 1:
            minor, patch = minor + 1, 0
        else:
            patch += 1
    return f"{major}.{minor}.{patch}"


if __name__ == "__main__":
    if sys.argv[1:] == ["check-title"]:
        change_type(sys.stdin.read().strip())
    elif not sys.argv[1:]:
        print(next_version())
    else:
        raise SystemExit("usage: version.py [check-title]")
