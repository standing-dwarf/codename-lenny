<p align="center">
  <img src="https://static.wikia.nocookie.net/characters/images/8/87/Id_2784_lenny-.webp/revision/latest?cb=20240506205353" width="200" align="center"/>
</p>

# codename-lenny

Lenny is a language-agnostic CLI for learning concepts through small, incremental, verifiable exercises. It was inspired by [Rustlings](https://github.com/rust-lang/rustlings).

## Install

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/). Run `make install` to install Lenny as a uv tool. Ensure uv's executable directory is on `PATH` (`uv tool update-shell` can configure it).

## Usage

<table>
<tr>
<td valign="top">
<ol>
<li>In your project directory, run <code>lenny init</code>. This creates <code>.lenny/</code> and installs the <code>lenny-create</code> skill at <code>.agents/skills/lenny-create/SKILL.md</code> (re-running it replaces the skill).</li>
<li>Ask a coding agent that supports skills to create a course, for example: “Use <code>lenny-create</code> to teach me, a Python beginner, how to build an HTTP server.” If the agent doesn't discover the skill, point it to the path above. It will report the course slug and any prerequisites.</li>
<li>Review the test commands in <code>.lenny/&lt;slug&gt;/course.toml</code> before running them: they execute locally without a sandbox. Then run <code>lenny learn &lt;slug&gt;</code> from your project directory; for example, <code>lenny learn python-http-server</code> if that's the slug the agent chose.</li>
<li>Read the instructions and edit the shared files in <code>.lenny/&lt;slug&gt;/src/</code>. Lenny runs the current exercise's test on entry and when <code>src/</code> changes. Once it passes, press <code>n</code> for the next exercise. Press <code>x</code> to reset progress, <code>q</code> to quit, and use the arrow or page keys to scroll.</li>
</ol>
</td>
<td valign="top"><img src="assets/image.png" width="800" alt="Lenny exercise interface"/></td>
</tr>
</table>

Progress is saved in `.lenny/<slug>/progress`; advancing or resetting does not change your source files. Courses using the old per-exercise `dir` and `depends_on` format must be migrated to the shared layout; Lenny does not move or delete their files.

## Development

Run `make setup` to install development dependencies and enable the Git hooks. They lint and format Python files with Ruff when you commit; run `uv run pre-commit run --all-files` to check tracked files manually. The hooks may modify files, which you can review and stage before committing again.

Run the test suite with `make test`; uv will set up the project environment.