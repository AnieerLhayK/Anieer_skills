"""Validate the exported collection without importing Workspace."""
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = {"disk-scan-reporter", "windows-ai-storage-governor"}
UNSAFE = re.compile(
    r"(?i)\b[a-z]:[\\/]+(?:users[\\/]+(?!name\b)[\w.-]+|ai[\\/]+workspace)\b"
    r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
    r"|\b(?:ghp_|github_pat_|sk-)[a-z0-9_-]{20,}"
)


def check_links(path, text):
    for link in re.findall(r"\]\(([^)\s]+)\)", text):
        url = urlsplit(link)
        if url.scheme or not url.path:
            continue
        target = (path.parent / unquote(url.path)).resolve()
        if not target.is_relative_to(ROOT) or not target.exists():
            raise ValueError(f"Broken local link in {path}: {link}")


def validate():
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    for name in filter(None, paths):
        path = ROOT / name
        text = path.read_text(encoding="utf-8-sig")
        if path.name.startswith(".env") or UNSAFE.search(text):
            raise ValueError(f"Possible private data in {name}")
        if path.suffix == ".py":
            compile(text, name, "exec")
        if name == "README.md" or path.name == "SKILL.md":
            check_links(path, text)
    roots = list((ROOT / "skills").glob("*/*"))
    if not roots:
        raise ValueError("Empty collection")
    for root in roots:
        entry = root / "SKILL.md"
        parts = re.split(r"(?m)^---\s*$", entry.read_text(encoding="utf-8-sig"), maxsplit=2)
        if len(parts) != 3 or parts[0].strip() or not parts[2].strip():
            raise ValueError(f"Invalid front matter or empty body in {entry}")
        data = yaml.safe_load(parts[1])
        if data.get("name") != root.name or not str(data.get("description") or "").strip():
            raise ValueError(f"Invalid name or description in {entry}")


def main():
    windows = sys.platform == "win32"
    if not windows:
        validate()
    for tests in sorted((ROOT / "skills").glob("*/*/tests")):
        if (tests.parent.name in WINDOWS) == windows:
            print(f"Testing {tests.parent.name}", flush=True)
            subprocess.run([sys.executable, "-m", "unittest", "discover", "tests"],
                           cwd=tests.parent, check=True)


if __name__ == "__main__":
    main()
