import curses
from dataclasses import dataclass


@dataclass(frozen=True)
class Color:
    pair: int
    foreground: int
    fallback: int

    def configure(self) -> None:
        foreground = self.foreground if curses.COLORS >= 256 else self.fallback
        curses.init_pair(self.pair, foreground, -1)

    @property
    def style(self) -> int:
        return curses.color_pair(self.pair)


DEFAULT = 0
PRIMARY = Color(pair=1, foreground=253, fallback=curses.COLOR_CYAN)
MUTED = Color(pair=2, foreground=240, fallback=curses.COLOR_WHITE)
SECONDARY = Color(pair=3, foreground=248, fallback=curses.COLOR_YELLOW)
ERROR = Color(pair=4, foreground=174, fallback=curses.COLOR_RED)
SUCCESS = Color(pair=5, foreground=108, fallback=curses.COLOR_GREEN)
PALETTE = (PRIMARY, MUTED, SECONDARY, ERROR, SUCCESS)
