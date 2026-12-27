"""README.md is also the project page on PyPI, where relative links lead nowhere."""
import re
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"


def test_readme_links_work_outside_the_repository():
    targets = re.findall(r"\]\(([^)\s]+)\)", README.read_text(encoding="utf-8"))
    assert targets
    assert not [t for t in targets if not t.startswith(("https://", "http://", "#"))]
