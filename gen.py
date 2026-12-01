import html
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ElementTree
from pathlib import Path

GITHUB_USER = "MagiShira"
BLOG_FEED = "https://magishira.dev/blog/feed.xml"
USER_AGENT = "profile-readme-bot"
CLOCK_FILLED_IN_BY_WORKER = "--:--"
OUTPUT = Path(__file__).parent / "terminal.svg"
NO_POSTS_YET = "nothing here yet"

COLUMNS = 88
INFO_COLUMN = 42
CHAR_WIDTH = 8.4
LINE_HEIGHT = 20
FONT_SIZE = 14
PADDING = 24
FIRST_BASELINE = 34
BOTTOM_MARGIN = 22
TITLE_BAR_HEIGHT = 30
CORNER_RADIUS = 10
SECONDS_PER_TYPED_CHAR = 0.08
BEAT_SECONDS = 0.5
MONOSPACE = "'JetBrainsMono Nerd Font','JetBrains Mono',SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"

BACKGROUND = "#2e3440"
TITLE_BAR = "#3b4252"
TEXT = "#d8dee9"
BRIGHT_TEXT = "#eceff4"
MUTED = "#9198a1"
DIRECTORY = "#8be9fd"
GIT_STATUS = "#769ff0"
GIT_STATUS_BADGE = "#394260"
PROMPT_ARROW = "#a3be8c"
CLOCK = "#a0a9cb"
INFO_KEY = "#81a1c1"
INFO_TITLE = "#88c0d0"
WINDOW_BUTTONS = ["#bf616a", "#ebcb8b", "#a3be8c"]
NORD_SWATCHES = ["#3b4252", "#bf616a", "#a3be8c", "#ebcb8b", "#81a1c1", "#b48ead", "#88c0d0", "#e5e9f0"]

TRANS_BLUE = "#5bcefa"
TRANS_PINK = "#f5a9b8"
TRANS_WHITE = "#ffffff"
BLAHAJ = [
    ("                     ,(/", TRANS_BLUE),
    ("                    (((               (/", TRANS_WHITE),
    ("                  /###/             ((/", TRANS_BLUE),
    ("        *****//////////*     (*   (#(", TRANS_PINK),
    ("  ((((/(/(//(((/((((((((/(#(#(#/(/*&(#", TRANS_PINK),
    ("  (################(((((/(/(#(//      ,", TRANS_BLUE),
    ("      ..*(###((#((##((((//,", TRANS_WHITE),
    ("        . ......,%#((/", TRANS_BLUE),
    ("                    &(/((((#", TRANS_PINK),
]

HOSTNAME = "shira@magishira.dev"
DIRECTORY_PATH = "~/code/MagiShira"
BRANCH = "main"
SITE = "https://magishira.dev"
DESCRIPTION = "shira@magishira.dev: Shira, she/they, IT professional. Endpoint management at UNR. https://magishira.dev"
ABOUT = [
    ("Name", "Shira"),
    ("Pronouns", "she/they"),
    ("Role", "IT professional"),
    ("Work", "Endpoint management @ UNR"),
    ("Site", SITE),
]

ANIMATIONS = """
.hidden-until { animation: hide 1ms backwards; } @keyframes hide { from, to { opacity: 0; } }
.cursor { animation: blink 1.1s steps(1) infinite; } @keyframes blink { 50% { opacity: 0; } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
"""


def fetch(url: str) -> bytes:
    headers = {"User-Agent": USER_AGENT}
    if "api.github.com" in url and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as response:
        return response.read()


def star_total() -> int:
    repos = json.loads(fetch(f"https://api.github.com/users/{GITHUB_USER}/repos?per_page=100&type=owner"))
    return sum(repo["stargazers_count"] for repo in repos if not repo["fork"])


def latest_post_title(feed: bytes) -> str:
    newest = ElementTree.fromstring(feed).find("channel/item")
    if newest is None:
        return NO_POSTS_YET
    return newest.findtext("title").strip()


def shortened(text: str, width: int) -> str:
    if len(text) <= width:
        return text
    return text[:width - 1] + "…"


def x_of(column: float) -> float:
    return PADDING + column * CHAR_WIDTH


def baseline_of(row: float) -> float:
    return FIRST_BASELINE + row * LINE_HEIGHT


def hidden_until(seconds: float | None) -> str:
    if seconds is None:
        return ""
    return f' class="hidden-until" style="animation-delay:{seconds:.2f}s"'


class Screen:
    def __init__(self) -> None:
        self.elements: list[str] = []

    def write(self, column: float, row: float, text: str, color: str, bold: bool = False, appears_at: float | None = None) -> None:
        weight = ' font-weight="bold"' if bold else ""
        for word in re.finditer(r"\S+", text):
            self.elements.append(
                f'<text x="{x_of(column + word.start()):.1f}" y="{baseline_of(row):.0f}" fill="{color}"{weight}{hidden_until(appears_at)}'
                f' textLength="{len(word.group()) * CHAR_WIDTH:.1f}" lengthAdjust="spacingAndGlyphs">{html.escape(word.group())}</text>'
            )

    def type_out(self, column: float, row: float, command: str, starting_at: float) -> float:
        for index, character in enumerate(command):
            self.write(column + index, row, character, TEXT, appears_at=starting_at + index * SECONDS_PER_TYPED_CHAR)
        return starting_at + len(command) * SECONDS_PER_TYPED_CHAR

    def badge(self, column: float, row: float, text: str) -> None:
        self.elements.append(
            f'<rect x="{x_of(column):.1f}" y="{baseline_of(row) - 14:.0f}" width="{(len(text) + 2) * CHAR_WIDTH:.1f}" height="19" rx="3" fill="{GIT_STATUS_BADGE}"/>'
        )
        self.write(column + 1, row, text, GIT_STATUS)

    def branch_icon(self, column: float, row: float) -> None:
        x = x_of(column) + 1
        y = baseline_of(row) - 11
        self.elements.append(
            f'<g stroke="{MUTED}" stroke-width="1.4" fill="none">'
            f'<circle cx="{x + 2}" cy="{y + 1.5}" r="1.6"/><circle cx="{x + 2}" cy="{y + 11}" r="1.6"/><circle cx="{x + 7}" cy="{y + 3.5}" r="1.6"/>'
            f'<path d="M{x + 2} {y + 3}V{y + 9.4}M{x + 7} {y + 5}c0 3-5 2.5-5 4.5"/></g>'
        )

    def cursor(self, column: float, row: float, appears_at: float) -> None:
        self.elements.append(
            f'<g{hidden_until(appears_at)}><rect class="cursor" x="{x_of(column):.1f}" y="{baseline_of(row) + 2:.0f}" width="{CHAR_WIDTH:.1f}" height="2.5" fill="{TEXT}"/></g>'
        )

    def swatches(self, column: float, row: float, colors: list[str]) -> None:
        for index, color in enumerate(colors):
            self.elements.append(
                f'<rect x="{x_of(column + index * 3):.1f}" y="{baseline_of(row) - 14:.0f}" width="{3 * CHAR_WIDTH:.1f}" height="18" fill="{color}"/>'
            )

    def reveal_from(self, seconds: float) -> None:
        self.elements.append(f"<g{hidden_until(seconds)}>")

    def end_reveal(self) -> None:
        self.elements.append("</g>")

    def window(self, title: str, last_row: float, description: str) -> str:
        width = PADDING * 2 + COLUMNS * CHAR_WIDTH
        height = TITLE_BAR_HEIGHT + baseline_of(last_row) + BOTTOM_MARGIN
        buttons = "".join(f'<circle cx="{20 + index * 20}" cy="15" r="6" fill="{color}"/>' for index, color in enumerate(WINDOW_BUTTONS))
        title_bar = (
            f'<path d="M0 {CORNER_RADIUS}a{CORNER_RADIUS} {CORNER_RADIUS} 0 0 1 {CORNER_RADIUS}-{CORNER_RADIUS}h{width - 2 * CORNER_RADIUS:.0f}'
            f'a{CORNER_RADIUS} {CORNER_RADIUS} 0 0 1 {CORNER_RADIUS} {CORNER_RADIUS}v{TITLE_BAR_HEIGHT - CORNER_RADIUS}h-{width:.0f}z" fill="{TITLE_BAR}"/>'
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" width="{width:.0f}" height="{height:.0f}" role="img" aria-label="{html.escape(description)}">\n'
            f"<style>{ANIMATIONS}</style>\n"
            f'<rect width="100%" height="100%" rx="{CORNER_RADIUS}" fill="{BACKGROUND}"/>\n'
            f"{title_bar}\n{buttons}"
            f'<text x="{width / 2:.0f}" y="20" text-anchor="middle" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="13">{html.escape(title)}</text>\n'
            f'<g transform="translate(0 {TITLE_BAR_HEIGHT})" font-family="{MONOSPACE}" font-size="{FONT_SIZE}" xml:space="preserve">\n'
            + "\n".join(self.elements)
            + "\n</g></svg>\n"
        )


def prompt(screen: Screen, row: float, command: str, clock: str, typing_starts: float, with_cursor: bool = False) -> float:
    screen.write(0, row, "∧", BRIGHT_TEXT)
    screen.write(2, row, DIRECTORY_PATH, DIRECTORY, bold=True)
    column = 2 + len(DIRECTORY_PATH) + 1
    screen.branch_icon(column, row)
    screen.write(column + 2, row, BRANCH, MUTED)
    column += 2 + len(BRANCH) + 1
    screen.badge(column, row, "!")
    column += 4
    screen.write(column, row, "❯", PROMPT_ARROW, bold=True)
    time = f"◷ {clock}"
    screen.write(COLUMNS - len(time), row, time, CLOCK)
    command_column = column + 2
    typed = screen.type_out(command_column, row, command, typing_starts)
    if with_cursor:
        screen.cursor(command_column + len(command), row, typed)
    return typed


def fastfetch(screen: Screen, stars: int, latest_post: str) -> int:
    for row, (line, color) in enumerate(BLAHAJ, start=2):
        screen.write(0, row, line, color)
    screen.write(INFO_COLUMN, 1, HOSTNAME, INFO_TITLE, bold=True)
    screen.write(INFO_COLUMN, 2, "-" * len(HOSTNAME), TEXT)
    latest_width = COLUMNS - INFO_COLUMN - len("Latest: ")
    about = ABOUT + [("Stars", f"★ {stars}"), ("Latest", shortened(latest_post, latest_width))]
    for row, (key, value) in enumerate(about, start=3):
        screen.write(INFO_COLUMN, row, f"{key}:", INFO_KEY, bold=True)
        screen.write(INFO_COLUMN + len(key) + 2, row, value, TEXT)
    swatch_row = 3 + len(about) + 1
    screen.swatches(INFO_COLUMN, swatch_row, NORD_SWATCHES)
    return swatch_row


def terminal(stars: int, latest_post: str, clock: str) -> str:
    screen = Screen()
    typed = prompt(screen, 0, "fastfetch", clock, typing_starts=BEAT_SECONDS)
    output_appears = typed + BEAT_SECONDS
    screen.reveal_from(output_appears)
    last_output_row = fastfetch(screen, stars, latest_post)
    screen.end_reveal()
    next_prompt_row = last_output_row + 2
    next_prompt_appears = output_appears + BEAT_SECONDS
    screen.reveal_from(next_prompt_appears)
    prompt(screen, next_prompt_row, f"xdg-open {SITE}", clock, typing_starts=next_prompt_appears + BEAT_SECONDS, with_cursor=True)
    screen.end_reveal()
    return screen.window(f"{HOSTNAME} — zsh", next_prompt_row, DESCRIPTION)


if __name__ == "__main__":
    OUTPUT.write_text(terminal(star_total(), latest_post_title(fetch(BLOG_FEED)), CLOCK_FILLED_IN_BY_WORKER))
