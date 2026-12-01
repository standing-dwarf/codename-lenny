<p align="center">
  <img src="https://static.wikia.nocookie.net/characters/images/8/87/Id_2784_lenny-.webp/revision/latest?cb=20240506205353" width="200" align="center"/>
</p>

# codename-lenny

Lenny is a language-agnostic CLI for learning concepts through small, incremental, verifiable exercises. It was inspired by [Rustlings](https://github.com/rust-lang/rustlings).

## Install

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/). Run `make install` to install Lenny as a uv tool. Ensure uv's executable directory is on `PATH` (`uv tool update-shell` can configure it).

## Create a course

1. Run `lenny init` in your project directory. This creates `.lenny/` and installs the bundled `lenny-create` skill at `.agents/skills/lenny-create/SKILL.md`. Re-running it replaces that skill.
2. Start a coding agent that supports skills from `.agents/skills/` in the same project. Use `lenny-create` to make a course, for instance: “Teach me how to rewrite this component in python,” or “Teach me how to create an http server in golanf”. Give it your experience level and learning goal for a more relevant course. If your agent does not discover the skill automatically, point it to `.agents/skills/lenny-create/SKILL.md`.
3. The agent creates a new `.lenny/<slug>/` course and tells you its slug and any runtime prerequisites. Review the course's test commands before running it: they execute locally without a sandbox.

## Run a course

- Run `lenny run <slug>` from the project directory to open `.lenny/<slug>/course.toml` in a terminal. Edit the course's shared files in `.lenny/<slug>/src/` as you work. Use `n` for next, `i` to toggle instructions and resources, `x` to reset progress, and `q` to quit. Use the arrow or page keys to scroll output.
- A course contains shared learner files in `src/`, `course.toml`, and `progress`. Tests can live wherever the language's conventions require, including alongside the learner files. Each exercise's `test` is a command array, such as `test = ["python3", "-B", "tests/exercise-00.py"]` or `test = ["go", "test", "./src", "-run", "^TestExercise01$"]` (with a suitable Go module). Use the language's test tools and select the current exercise's checks. Verify the selector matches: for example, `go test -run` can succeed without running any tests.
- Lenny runs the current exercise's `test` command from the course directory on entry and whenever `src/` changes (checked every half second). No shell is run implicitly. Changes outside `src/` do not trigger checks or invalidate a pass, so learner-editable files belong in `src/`. `n` advances only after the test passes; an exercise without a test cannot advance. Commands run without a sandbox and cannot accept terminal input; review them before opening a course. Checks should not modify `src/`, or they may trigger repeatedly; put build artifacts elsewhere.
- Advancing and resetting preserve the shared `src/` files. Courses using the former per-exercise `dir` and `depends_on` format must be migrated to the shared layout; Lenny does not move or delete their files.
- Progress is stored in `.lenny/<slug>/progress`; an empty or missing file starts at the first exercise.

## Development

Run `make setup` to install development dependencies and enable the Git hooks. They lint and format Python files with Ruff when you commit; run `uv run pre-commit run --all-files` to check tracked files manually. The hooks may modify files, which you can review and stage before committing again.

Run the test suite with `make test`; uv will set up the project environment.