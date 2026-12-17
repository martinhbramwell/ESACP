"""Shared argparse front for the session-integrity lints (#756).

`agenda_lint`, `plan_lint` and `deflection_lint` each read `sys.argv[1]` as a
path with no argument parsing, so `--help` was opened as a file and crashed
with FileNotFoundError. This front gives all three the same optional
positional `path` plus `-h/--help`; the caller keeps its own no-arg default
(latest agenda, or stdin for deflection_lint).
"""

import argparse
from pathlib import Path


def build_parser(prog, description, path_help, epilog=None):
    """Argparse parser with a single optional positional `path`."""
    parser = argparse.ArgumentParser(prog=prog, description=description, epilog=epilog)
    parser.add_argument("path", nargs="?", type=Path, help=path_help)
    return parser


def parse_path(prog, description, path_help, epilog=None, argv=None):
    """Return the optional Path argument (None when omitted); --help exits 0."""
    parser = build_parser(prog, description, path_help, epilog)
    return parser.parse_args(argv).path
