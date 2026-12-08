"""PreToolUse hook: block tool calls that touch secret files or write git history.

Reads the hook payload on stdin. Exit code 2 blocks the call and sends the
message on stderr back to Claude. Only paths and shell commands are checked,
never file content, so docs that *mention* .env can still be written.
"""

import json
import re
import sys

# .env, .env.local, backend/.env ... but not .env.example
ENV_FILE = re.compile(r"(?<![\w])\.env(?![\w])(?!\.example\b)")

OTHER_SECRETS = re.compile(
    r"\.tfstate\b"
    r"|\.pem\b"
    r"|\.secret\.tfvars\b"
    r"|credentials\.json\b"
    r"|[/\\]\.aws([/\\]|\b)"
    r"|[/\\]\.ssh([/\\]|\b)",
    re.IGNORECASE,
)

FIELDS = ("command", "file_path", "path", "glob", "notebook_path")

# Git operations reserved for the user: commit, push, creating/renaming/deleting branches.
# `git -C dir ...` and `git -c key=val ...` prefixes are tolerated.
_GIT = r"\bgit(?:\s+-[Cc]\s+\S+)*\s+"
GIT_FORBIDDEN = re.compile(
    _GIT + r"(?:"
    r"commit\b"
    r"|push\b"
    r"|checkout\s+(?:.*\s)?-[bB]\b"
    r"|switch\s+(?:.*\s)?(?:-[cC]\b|--create\b|--force-create\b)"
    r"|worktree\s+add\b"
    r"|branch\s+(?!(?:-a|-r|-l|-v|-vv|--all|--remotes|--list|--show-current"
    r"|--verbose|--contains|--merged|--no-merged)(?=[\s;&|)]|$))[^\s;&|)]"
    r")",
    re.IGNORECASE,
)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    tool_input = payload.get("tool_input") or {}
    command = tool_input.get("command")
    if isinstance(command, str) and GIT_FORBIDDEN.search(command):
        print(
            "Blocked by project policy: Claude may not commit, push, or create, "
            "rename or delete branches. Suggest the git command to the user instead.",
            file=sys.stderr,
        )
        return 2
    for field in FIELDS:
        value = tool_input.get(field)
        if not isinstance(value, str):
            continue
        if ENV_FILE.search(value) or OTHER_SECRETS.search(value):
            print(
                f"Blocked by project policy: '{field}' references a secret file "
                "(.env, tfstate, keys, cloud credentials). Ask the user to do this "
                "step themselves. .env.example is allowed.",
                file=sys.stderr,
            )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
