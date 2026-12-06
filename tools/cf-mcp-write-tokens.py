#!/usr/bin/env python3
"""Write fresh OAuth tokens to all mcp-remote version dirs.

Invoked by tools/cf-mcp-refresh after a successful refresh_token exchange.
Reads the new token JSON from stdin; mcp_auth_dir + url_hash via argv.
Replaces a bash heredoc that fed Python through three escaping layers (#276).
"""
import glob
import json
import os
import sys


def main() -> int:
    if len(sys.argv) != 3:
        print(
            "usage: cf-mcp-write-tokens.py <mcp_auth_dir> <url_hash>",
            file=sys.stderr,
        )
        return 2

    mcp_auth_dir, url_hash = sys.argv[1], sys.argv[2]
    new_tokens = json.load(sys.stdin)

    # Every version dir where this client is registered gets the tokens —
    # including dirs with no tokens file yet. The installed mcp-remote may
    # read a dir named for a different version than it reports (#750).
    pattern = os.path.join(mcp_auth_dir, f"mcp-remote-*/{url_hash}_client_info.json")
    written = 0
    for info in glob.glob(pattern):
        path = os.path.join(os.path.dirname(info), f"{url_hash}_tokens.json")
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            json.dump(new_tokens, fh, indent=2)
        written += 1
    if written == 0:
        print(f"cf-mcp-refresh: no {url_hash}_client_info.json under {mcp_auth_dir}",
              file=sys.stderr)
        return 1

    print(f"cf-mcp-refresh: ✅ token refreshed and written to {written} version dir(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
