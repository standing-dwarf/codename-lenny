import re

from codename_dolly.app import FramedApp, sanitize_text
from codename_dolly.widgets.markdown import Markdown
from codename_dolly.widgets.panel import Panel
from codename_dolly.widgets.toast import Toast
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.widgets import Footer, Static

from codename_lenny.internal.course import Course


def _failure_summary(course: Course) -> str:
    lines = [line.strip() for line in course.output.splitlines() if line.strip()]
    for pattern in (
        r"(?i)(?:\b[\w.]*(?:error|exception|failure)\b(?:\[[^\]]*\])?\s*:|\bpanicked\b|\bassertion\b.*\bfailed\b)",
        r"(?i)\b(?:fail|failed)\b",
    ):
        match = next(
            (line for line in reversed(lines) if re.search(pattern, line)), None
        )
        if match is not None:
            return match
    return lines[-1] if lines else course.message


class Whiteboard(FramedApp):
    """Display the current exercise and test feedback."""

    CSS = """
    #instructions,
    #resources {
        height: auto;
    }
    """

    BINDINGS = [
        Binding("e", "toggle_expand", "Expand"),
        Binding("n", "next_exercise", "Next"),
        Binding("j", "jump", "Jump"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, course: Course) -> None:
        super().__init__()
        self.course = course
        self.expanded = False
        self.jumping = False

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="content"):
            with Panel(title="Your task", id="task-panel"):
                yield Markdown(id="instructions")
            with Panel(title="Resources", id="resources-panel"):
                yield Markdown(id="resources")
            yield Static(id="notice", classes="notice", markup=False)
            yield Toast(title="Tests", id="test-panel")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#content", VerticalScroll).focus()
        self._render_course()
        self.set_interval(0.1, self._tick)

    def _tick(self) -> None:
        changed = self.course.poll()

        if self.jumping:
            if self.course.current_test_passed():
                if self.course.is_last_exercise:
                    self.exit()
                    return
                self.course.next_exercise()
                self._reset_view()
                self._render_course()
                return
            if self.course.passed is False:
                self.jumping = False

        if changed:
            self._render_course()

    def action_toggle_expand(self) -> None:
        self.expanded = not self.expanded
        self._render_test()

    def action_next_exercise(self) -> None:
        self.jumping = False
        was_last = self.course.is_last_exercise
        if self.course.next_exercise():
            if was_last:
                self.exit()
                return
            self._reset_view()
        self._render_course()

    def action_jump(self) -> None:
        self.course.notice = ""
        self.jumping = True
        self._tick()
        self._render_course()

    def _reset_view(self) -> None:
        self.expanded = False
        self.query_one("#content", VerticalScroll).scroll_home(animate=False)

    def _render_course(self) -> None:
        self.set_frame_title(
            "lenny",
            self.course.name,
            f"Exercise {self.course.exercise_number}/{self.course.exercise_count}",
        )
        self.query_one("#instructions", Markdown).set_text(
            sanitize_text(self.course.exercise.instructions.strip())
        )

        resources = self.course.exercise.resources
        self.query_one("#resources-panel", Panel).display = bool(resources)
        if resources:
            self.query_one("#resources", Markdown).set_text(
                sanitize_text("\n".join(f"- {item}" for item in resources))
            )

        notice_widget = self.query_one("#notice", Static)
        notice_widget.display = bool(self.course.notice)
        notice_widget.update(sanitize_text(self.course.notice))

        self._render_test()

    def _render_test(self) -> None:
        panel = self.query_one("#test-panel", Toast)

        if self.course.passed is None:
            lines = [self.course.message]
        elif self.course.passed:
            lines = ["✓ Test passed", "All checks passed."]
        else:
            lines = ["✗ Test failed", _failure_summary(self.course)]

        if self.expanded:
            lines.extend(["", self.course.message])
            if self.course.output:
                lines.extend(["", self.course.output])

        panel.set_status(self.course.passed, "\n".join(lines))
