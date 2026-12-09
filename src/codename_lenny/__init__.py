from pathlib import Path

import typer

from codename_lenny.cmd.init import init
from codename_lenny.cmd.learn import learn
from codename_lenny.cmd.new import new

app = typer.Typer(name="lenny", no_args_is_help=True)


@app.command(name="init", help="Initialize Lenny in the current directory")
def init_command() -> None:
    try:
        init(Path.cwd())
    except (OSError, ValueError) as error:
        typer.echo(f"lenny: {error}", err=True)
        raise typer.Exit(code=1) from None


@app.command(name="new", help="Create a new course scaffold")
def new_command(slug: str) -> None:
    try:
        path = new(slug, Path.cwd())
    except (OSError, ValueError) as error:
        typer.echo(f"lenny: {error}", err=True)
        raise typer.Exit(code=1) from None
    typer.echo(str(path))


@app.command(name="learn", help="Learn with a course")
def learn_command(slug: str) -> None:
    try:
        code = learn(slug)
    except (OSError, ValueError) as error:
        typer.echo(f"lenny: {error}", err=True)
        raise typer.Exit(code=1) from None
    if code != 0:
        raise typer.Exit(code=code)


def main() -> None:
    app()
