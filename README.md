<p align="center">
  <img src="https://static.wikia.nocookie.net/characters/images/8/87/Id_2784_lenny-.webp/revision/latest?cb=20240506205353" width="200" align="center"/>
</p>

# codename-lenny

Lenny is a language-agnostic CLI for learning concepts through small, incremental, verifiable exercises. It was inspired by [Rustlings](https://github.com/rust-lang/rustlings).

## Install

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/). Run `make install` to install Lenny as a uv tool. Ensure uv's executable directory is on `PATH` (`uv tool update-shell` can configure it).

## Usage

<p align="center">
  <img src="assets/image.png" width="800" align="center"/>
</p>

1. In your project directory, run `lenny init`. This creates `.lenny/` and installs the `lenny-course` and `lenny-design` skills in `.agents/skills/` (re-running it replaces both skills).
2. Ask a coding agent that supports skills to create a course, for example: “Use `lenny-course` to teach me, a Python beginner, how to build an HTTP server.” If the agent doesn't discover the skill, point it to the path above. It will report the course slug and any prerequisites.
3. Review the test commands in `.lenny/<slug>/course.toml` before running them: they execute locally without a sandbox. Then run `lenny learn <slug>` from your project directory; for example, `lenny learn python-http-server` if that's the slug the agent chose.
4. Read the instructions and edit the shared files in `.lenny/<slug>/src/`. Lenny runs the current exercise's test on entry and when `src/` changes. Once it passes, press `n` for the next exercise, or to quit after the final exercise. Press `x` to reset progress, `q` to quit, and use the arrow or page keys to scroll.

Progress is saved in `.lenny/<slug>/.progress`; advancing or resetting does not change your source files. Lenny ignores the old per-exercise `dir` and `depends_on` fields, so courses using them must be migrated to the shared layout; Lenny does not move or delete their files.

## Development

Run `make setup` to install development dependencies and enable the Git hooks. They lint and format Python files with Ruff and type-check the project with ty when you commit; run `uv run pre-commit run --all-files` to check tracked files manually, or `uv run --locked ty check` to run the type checker alone. The hooks may modify files, which you can review and stage before committing again.

Run the test suite with `make test`; uv will set up the project environment.