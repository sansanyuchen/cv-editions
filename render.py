"""Render a UTF-8 résumé JSON file and a local stylesheet to standalone HTML."""

import argparse
import json
import re
import tempfile
from html import escape
from pathlib import Path


def object_at(value, location):
    if not isinstance(value, dict):
        raise ValueError(f"{location} must be a JSON object")
    return value


def list_at(value, location):
    if not isinstance(value, list):
        raise ValueError(f"{location} must be a JSON array")
    return value


def text_at(value, location, *, allow_empty=False):
    if not isinstance(value, str):
        raise ValueError(f"{location} must be a string")
    if not value.strip():
        if allow_empty:
            return ""
        raise ValueError(f"{location} must contain text")
    return escape(value)


def text_list(value, location, css_class):
    rows = []
    for index, item in enumerate(list_at(value, location)):
        text = text_at(item, f"{location}[{index}]", allow_empty=True)
        if text:
            rows.append(f'<li dir="auto">{text}</li>')
    if not rows:
        return ""
    return f'<ul class="{css_class}">\n' + "\n".join(rows) + "\n</ul>"


def render_entry(entry, location):
    entry = object_at(entry, location)
    heading = text_at(entry.get("heading"), f"{location}.heading")
    meta = text_at(entry.get("meta", ""), f"{location}.meta", allow_empty=True)
    bullets = text_list(entry.get("bullets", []), f"{location}.bullets", "bullets")
    meta_html = f'<p class="meta" dir="auto">{meta}</p>' if meta else ""
    return (
        '<article class="entry">\n'
        f'<header class="entry-head"><h3 dir="auto">{heading}</h3>{meta_html}</header>\n'
        f'{bullets}\n</article>'
    )


def render_section(section, index):
    location = f"sections[{index}]"
    section = object_at(section, location)
    title = text_at(section.get("title"), f"{location}.title")
    entries = list_at(section.get("entries"), f"{location}.entries")
    body = "\n".join(
        render_entry(entry, f"{location}.entries[{number}]")
        for number, entry in enumerate(entries)
    )
    return f'<section>\n<h2 dir="auto">{title}</h2>\n{body}\n</section>'


def render(document, css):
    document = object_at(document, "document")
    name = text_at(document.get("display_name"), "display_name")
    headline = text_at(document.get("headline"), "headline", allow_empty=True)
    contacts = text_list(document.get("contacts"), "contacts", "contacts")
    sections = list_at(document.get("sections"), "sections")
    body = "\n".join(render_section(section, i) for i, section in enumerate(sections))
    intro = f'<p class="headline" dir="auto">{headline}</p>' if headline else ""
    # In HTML raw-text elements a closing tag is recognized even in a CSS string.
    safe_css = re.sub(r"<(?=/style\b)", lambda _: r"\3c ", css, flags=re.IGNORECASE)
    return (
        '<!doctype html>\n<html lang="und">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{name}</title>\n<style>\n{safe_css}\n</style>\n</head>\n<body>\n'
        f'<main>\n<header class="identity">\n<h1 dir="auto">{name}</h1>\n'
        f'{intro}\n{contacts}\n</header>\n{body}\n</main>\n</body>\n</html>\n'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="UTF-8 JSON input")
    parser.add_argument("--style", type=Path, required=True, help="local CSS file")
    parser.add_argument("--out", type=Path, required=True, help="output HTML file")
    args = parser.parse_args()
    try:
        if args.out.resolve() in (args.source.resolve(), args.style.resolve()):
            raise ValueError("the output path must differ from both input paths")
        document = json.loads(args.source.read_text(encoding="utf-8-sig"))
        output = render(document, args.style.read_text(encoding="utf-8-sig"))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as staging:
            temporary = Path(staging) / "rendered.html"
            temporary.write_text(output, encoding="utf-8")
            temporary.replace(args.out)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
