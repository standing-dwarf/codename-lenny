import argparse
import sys
from pathlib import Path

from codename_lenny.init.init import init
from codename_lenny.learn.course import CourseError
from codename_lenny.learn.learn import learn as learn_course


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lenny")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Initialize Lenny in the current directory")
    learn_parser = commands.add_parser("learn", help="Learn with a course")
    learn_parser.add_argument("slug")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            init(Path.cwd())
        else:
            return learn_course(args.slug)
    except (OSError, UnicodeError, CourseError) as error:
        print(f"lenny: {error}", file=sys.stderr)
        return 1
    return 0
