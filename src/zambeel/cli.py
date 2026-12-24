"""Command-line interface for Zambeel."""

import argparse
from importlib.metadata import version


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="zambeel",
        description="A personal portable knowledge wallet.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {version('zambeel')}",
    )
    parser.parse_args()
    parser.print_help()


if __name__ == "__main__":
    main()
