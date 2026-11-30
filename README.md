<p align="center">
  <img src="https://static.wikia.nocookie.net/characters/images/8/87/Id_2784_lenny-.webp/revision/latest?cb=20240506205353" width="200" align="center"/>
</p>

# codename-lenny

Lenny is a language-agnostic CLI for learning concepts through small, incremental, verifiable exercises.

## Install

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/). Run `make install` to install Lenny as a uv tool. Ensure uv's executable directory is on `PATH` (`uv tool update-shell` can configure it).

## Use

- `lenny init` creates `.lenny/` and installs the bundled skill in `.agents/skills/lenny-create/`. Re-running it replaces that skill.
- `lenny run <slug>` opens `.lenny/<slug>/course.toml` in a terminal. Use `n` for next, `i` to toggle instructions and resources, `x` to reset progress, and `q` to quit. Use the arrow or page keys to scroll output.
- A course contains shared learner files in `src/`, one check file per exercise in `tests/`, `course.toml`, and `progress`. Each exercise's `test` is a command array, such as `test = ["python3", "-B", "tests/exercise-00.py"]`.
- Lenny runs the current exercise's `test` command from the course directory on entry and whenever `src/` changes (checked every half second). Changes outside `src/` do not trigger checks. `n` advances only after the test passes; an exercise without a test cannot advance. Commands run without a sandbox and cannot accept terminal input; review them before opening a course. Checks should not modify `src/`, or they may trigger repeatedly.
- Advancing and resetting preserve the shared `src/` files. Courses using the former per-exercise `dir` and `depends_on` format must be migrated to the shared layout; Lenny does not move or delete their files.
- Progress is stored in `.lenny/<slug>/progress`; an empty or missing file starts at the first exercise.

Run the test suite with `make test`; uv will set up the project environment.