import sys
from collections import Counter

from gen import NO_POSTS_YET, latest_post_title, shortened
from langs import current_path, lines_per_language, shares

failures: list[str] = []


def expect(ok: bool, message: str) -> None:
    if not ok:
        failures.append(message)


expect(latest_post_title(b"<rss><channel></channel></rss>") == NO_POSTS_YET, "an empty feed should say there are no posts yet")
expect(latest_post_title(b"<rss><channel><item><title> Hi </title></item></channel></rss>") == "Hi", "the newest post title should be trimmed")
expect(shortened("abcdef", 4) == "abc…", "long text should end in an ellipsis")
expect(shortened("abc", 4) == "abc", "short text should be left alone")

expect(current_path("src/{old.py => new.cs}") == "src/new.cs", "a renamed file should count as its new name")
expect(current_path("{old => new}/file.cs") == "new/file.cs", "a renamed folder should keep the file name")
expect(current_path("a.py => b.cs") == "b.cs", "a plain rename should use the new path")

log = "@@Fix it\n3\t1\ta.cs\n2\t0\tb.css\n-\t-\timage.png\n@@Agent host session x\n9\t9\tc.cs\n@@Import\n10001\t0\td.py\n@@Vendor\n5\t0\tnode_modules/e.js\n"
expect(lines_per_language(log) == Counter({"C#": 4}), f"only hand-written code should count: {lines_per_language(log)}")
expect(shares(Counter({"a": 2, "b": 1, "c": 1}), shown=2) == [("a", 0.5), ("b", 0.25), ("Other", 0.25)], "shares should add up to 100% with an Other remainder")

for message in failures:
    print(f"FAIL: {message}", file=sys.stderr)
print("tests FAILED" if failures else "tests OK")
sys.exit(1 if failures else 0)
