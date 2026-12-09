<p align="center">
  <img src="assets/image.png" width="800" align="center"/>
</p>

# codename-lenny

`Lenny` is a language-agnostic CLI for learning concepts through small, incremental, verifiable exercises. It was inspired by [Rustlings](https://github.com/rust-lang/rustlings).

## Install

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/). Run `make install` to install Lenny as a uv tool. Ensure uv's executable directory is on `PATH` (`uv tool update-shell` can configure it).

## Usage

I see two paths for using `Lenny`:
- learn an existing piece of code
- learn something new

### Learn an existin piece of code

This is the simplest usage:
- vibecode something great
- run `lenny init` in that repo
- `lenny` creates
  - an `.agents` folder with some skills
  - a `.lenny` folder to contain courses
- fire your harness of choice
- type `/skill:lenny-course` with a reference to the section you want to learn
- run `lenny learn <slug>`
- profit

### Learn something new

This involves more steps:
- have a problem
- run `lenny init` in a new repo
- `lenny` creates
  - an `.agents` folder with some skills
  - a `.lenny` folder to contain courses
- fire your harness of choice
- reflect on the problem with `/skill:lenny-understand`
- draft a chat-only simple solution with `/skill:lenny-design`
- type `/skill:lenny-course` with a reference to the section you want to learn
- run `lenny learn <slug>`
- profit

## Cheatsheet

| Command | Description |
| --- | --- |
| `lenny init` | Initialize `.lenny/` and install `lenny-understand`, `lenny-design`, and `lenny-course` in `.agents/skills/` (replaces previous copies). |
| `lenny learn <slug>` | Start an interactive session for `.lenny/<slug>/` from the first exercise, running tests on entry and when `src/` changes. Keys: `↑`/`↓` or `PgUp`/`PgDn` scroll, `e` expand/collapse test output, `n` next exercise (or quit after passing the last), `j` jump to the first failing exercise, `q` quit. |

## Development

Run `make setup` to install development dependencies and enable the Git hooks. They lint and format Python files with Ruff and type-check the project with ty when you commit; run `uv run pre-commit run --all-files` to check tracked files manually, or `uv run --locked ty check` to run the type checker alone. The hooks may modify files, which you can review and stage before committing again.

Run the test suite with `make test`; uv will set up the project environment.