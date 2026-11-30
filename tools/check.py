"""Check this repository's distributable Skill and documentation, without network access."""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from markdown_it import MarkdownIt

ENTRY_LIMIT = 12 * 1024
PACKAGE_LIMIT = 32 * 1024
PRIVATE = re.compile(
    r"/Users/[^/\s]+/|/home/[^/\s]+/|gh[pousr]_[A-Za-z0-9]{20,}"
    r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
)


class HtmlLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        self.links.extend(value for key, value in attrs if key in ("href", "src") and value)


def links(text):
    def walk(tokens):
        for token in tokens:
            if token.type in ("link_open", "image"):
                yield token.attrGet("href" if token.type == "link_open" else "src")
            if token.type in ("html_inline", "html_block"):
                html = HtmlLinks()
                html.feed(token.content)
                yield from html.links
            if token.children:
                yield from walk(token.children)

    return walk(MarkdownIt("commonmark").parse(text))


def validate(root):
    root = Path(root).resolve()
    skill = root / "skills" / "01-update"
    errors = []
    for directory in (root / "skills", skill):
        if directory.is_symlink() or not directory.resolve().is_relative_to(root):
            return [f"Skill directory must be local: {directory.relative_to(root)}"]

    def read(path):
        boundary = skill if path.is_relative_to(skill) else root
        if path.is_symlink() or not path.resolve().is_relative_to(boundary):
            errors.append(f"Resource must be local: {path.relative_to(root)}")
            return ""
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            errors.append(f"Cannot read {path.relative_to(root)}: {type(error).__name__}")
            return ""

    def mapping(text, label):
        try:
            value = yaml.safe_load(text)
        except yaml.YAMLError:
            errors.append(f"Invalid YAML: {label}")
            return {}
        if not isinstance(value, dict):
            errors.append(f"Expected YAML mapping: {label}")
            return {}
        return value

    entry = read(skill / "SKILL.md")
    front = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", entry, re.S)
    if not front:
        errors.append("SKILL.md requires YAML frontmatter")
    metadata = mapping(front.group(1), "SKILL.md") if front else {}
    if metadata.get("name") != skill.name:
        errors.append("Skill name must match its directory: 01-update")
    description = metadata.get("description")
    if not isinstance(description, str) or not 1 <= len(description.strip()) <= 1024:
        errors.append("Skill description must contain 1–1024 characters")

    ui = mapping(read(skill / "agents" / "openai.yaml"), "agents/openai.yaml")
    interface = ui.get("interface", {})
    if not isinstance(interface, dict):
        errors.append("interface must be a mapping")
        interface = {}
    for key in ("display_name", "short_description", "default_prompt"):
        if not isinstance(interface.get(key), str) or not interface[key].strip():
            errors.append(f"interface.{key} must be a nonempty string")
    short = interface.get("short_description")
    if isinstance(short, str) and not 25 <= len(short) <= 64:
        errors.append("short_description must contain 25–64 characters")
    prompt = interface.get("default_prompt")
    if isinstance(prompt, str) and not re.search(r"\$01-update(?![\w-])", prompt):
        errors.append("default_prompt must invoke $01-update")

    files = [path for path in skill.rglob("*") if path.is_file() or path.is_symlink()]
    if len(entry.encode("utf-8")) > ENTRY_LIMIT:
        errors.append("SKILL.md exceeds the 12 KiB entry budget")
    if sum(path.stat().st_size for path in files if not path.is_symlink()) > PACKAGE_LIMIT:
        errors.append("Skill exceeds the 32 KiB package budget")

    for path in [root / "README.md", *files]:
        if path.is_symlink():
            errors.append(f"Distributable resource must not be a symlink: {path.relative_to(root)}")
            continue
        if path.suffix.lower() not in (".md", ".yaml", ".yml"):
            continue
        text = read(path)
        label = path.relative_to(root)
        if PRIVATE.search(text):
            errors.append(f"Possible private material: {label}")
        if path.suffix.lower() != ".md":
            continue
        boundary = skill if path.is_relative_to(skill) else root
        for destination in links(text):
            parsed = urlsplit(destination)
            if parsed.scheme in ("http", "https", "mailto"):
                continue
            if not parsed.path and not parsed.scheme and not parsed.netloc:
                continue
            target = (path.parent / unquote(parsed.path)).resolve()
            if parsed.scheme or parsed.netloc or Path(unquote(parsed.path)).is_absolute():
                errors.append(f"Nonportable reference in {label}: {destination}")
            elif not target.is_relative_to(boundary):
                errors.append(f"Reference escapes its package in {label}: {destination}")
            elif not target.exists():
                errors.append(f"Missing reference in {label}: {destination}")
    return errors


if __name__ == "__main__":
    problems = validate(Path(__file__).resolve().parents[1])
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("PASS: Skill metadata, UI, local references, resource boundaries and size budgets")
