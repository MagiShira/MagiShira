import html
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
AUTHORS_FILE = HERE / "authors.txt"
OUTPUT = HERE / "langs.svg"
DEFAULT_REPOS = Path.home() / "code"

COMMIT_MARKER = "@@"
AGENT_CHECKPOINT = "Agent host session"
LARGEST_HAND_WRITTEN_COMMIT = 10_000
LANGUAGES_SHOWN = 5
BAR_WIDTH = 800

GENERATED_PATHS = re.compile(r"(^|/)(node_modules|vendor|dist|build|bin|obj|wwwroot/lib)/|\.min\.")
RENAME = re.compile(r"\{[^{}]* => ([^{}]*)\}")

CODE_EXTENSIONS = {
    ".cs": "C#", ".razor": "C#", ".cshtml": "C#",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".py": "Python",
    ".ps1": "PowerShell", ".psm1": "PowerShell",
    ".rs": "Rust",
    ".php": "PHP",
    ".go": "Go",
    ".sh": "Shell", ".bash": "Shell", ".zsh": "Shell",
    ".c": "C", ".h": "C", ".cpp": "C++",
    ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
    ".lua": "Lua", ".rb": "Ruby", ".nix": "Nix", ".sql": "SQL",
}

GITHUB_COLORS = {
    "C#": "#178600",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "PowerShell": "#5391fe",
    "Rust": "#dea584",
    "PHP": "#4F5D95",
    "Shell": "#89e051",
}
UNLISTED_COLOR = "#8b949e"


def authors() -> list[str]:
    if not AUTHORS_FILE.exists():
        sys.exit(f"Put one git author pattern per line in {AUTHORS_FILE.name}, e.g. an email address.")
    return [line.strip() for line in AUTHORS_FILE.read_text().splitlines() if line.strip()]


def commits_by(repo: Path, patterns: list[str]) -> str:
    authored_by = [f"--author={pattern}" for pattern in patterns]
    command = ["git", "-C", str(repo), "log", "--all", "--no-merges", "--numstat", f"--format={COMMIT_MARKER}%s", *authored_by]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout


def current_path(path: str) -> str:
    return RENAME.sub(r"\1", path).split(" => ")[-1]


def changed_files(commit: str) -> tuple[str, list[tuple[int, str]]]:
    subject, *rows = commit.split("\n")
    text_changes = [row.split("\t") for row in rows if row.count("\t") == 2 and not row.startswith("-")]
    return subject, [(int(added) + int(removed), current_path(path)) for added, removed, path in text_changes]


def is_hand_written(subject: str, changes: list[tuple[int, str]]) -> bool:
    return AGENT_CHECKPOINT not in subject and sum(lines for lines, _ in changes) <= LARGEST_HAND_WRITTEN_COMMIT


def language_of(path: str) -> str | None:
    if GENERATED_PATHS.search(path):
        return None
    return CODE_EXTENSIONS.get(Path(path).suffix.lower())


def lines_per_language(log: str) -> Counter:
    languages = Counter()
    for commit in log.split(COMMIT_MARKER)[1:]:
        subject, changes = changed_files(commit)
        if not is_hand_written(subject, changes):
            continue
        for lines, path in changes:
            language = language_of(path)
            if language:
                languages[language] += lines
    return languages


def shares(languages: Counter, shown: int = LANGUAGES_SHOWN) -> list[tuple[str, float]]:
    total = sum(languages.values())
    top = [(language, lines / total) for language, lines in languages.most_common(shown)]
    other = 1 - sum(share for _, share in top)
    if other > 1e-9:
        top.append(("Other", other))
    return top


def language_bar(language_shares: list[tuple[str, float]]) -> str:
    segments = []
    legend = []
    start = 0.0
    slot_width = BAR_WIDTH / len(language_shares)
    for index, (language, share) in enumerate(language_shares):
        color = GITHUB_COLORS.get(language, UNLISTED_COLOR)
        slot = index * slot_width
        segments.append(f'<rect x="{start:.1f}" width="{share * BAR_WIDTH:.1f}" height="8" fill="{color}"/>')
        legend.append(
            f'<circle cx="{slot + 5:.0f}" cy="31" r="5" fill="{color}"/>'
            f'<text x="{slot + 15:.0f}" y="35" fill="{UNLISTED_COLOR}">{html.escape(language)} {share:.1%}</text>'
        )
        start += share * BAR_WIDTH
    description = "Languages: " + ", ".join(f"{language} {share:.0%}" for language, share in language_shares)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BAR_WIDTH} 44" width="{BAR_WIDTH}" height="44" role="img" aria-label="{html.escape(description)}">'
        f'<clipPath id="rounded"><rect width="{BAR_WIDTH}" height="8" rx="4"/></clipPath>'
        f'<g clip-path="url(#rounded)">{"".join(segments)}</g>'
        f"<g font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif\" font-size=\"12\">{''.join(legend)}</g></svg>\n"
    )


def main() -> None:
    repos_folder = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else DEFAULT_REPOS
    patterns = authors()
    languages = Counter()
    for repo in sorted(folder for folder in repos_folder.iterdir() if (folder / ".git").exists()):
        languages += lines_per_language(commits_by(repo, patterns))
    language_shares = shares(languages)
    OUTPUT.write_text(language_bar(language_shares))
    print(", ".join(f"{language} {share:.1%}" for language, share in language_shares))


if __name__ == "__main__":
    main()
