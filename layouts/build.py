"""Build a two-page résumé from a local JSON file and a bundled layout."""

import argparse
from html import escape
import json
from pathlib import Path
import tempfile


THEMES = ("ribbon", "card", "swiss")
SECTIONS = ("education", "experience", "projects", "skills", "activities")
HERE = Path(__file__).resolve().parent


def as_object(value, location):
    if not isinstance(value, dict):
        raise ValueError(f"{location} must be an object")
    return value


def as_list(value, location):
    if not isinstance(value, list):
        raise ValueError(f"{location} must be a list")
    return value


def text(value, location, *, optional=False):
    if not isinstance(value, str) or (not optional and not value.strip()):
        raise ValueError(f"{location} must contain text")
    return escape(value.strip())


def entry_html(value, path):
    entry = as_object(value, path)
    heading = text(entry.get("heading"), path + ".heading")
    role, period, subheading = (
        text(entry.get(k, ""), path + "." + k, optional=True)
        for k in ("role", "period", "subheading")
    )
    items = [
        "<li>" + text(item, f"{path}.bullets[{i}]") + "</li>"
        for i, item in enumerate(as_list(entry.get("bullets", []), path + ".bullets"))
    ]
    role_html = f'<span class="role">{role}</span>' if role else ""
    date_html = f'<span class="period">{period}</span>' if period else ""
    lead = f'<p class="subheading">{subheading}</p>' if subheading else ""
    bullets = '<ul class="details">' + "".join(items) + "</ul>" if items else ""
    return (
        f'<article class="entry"><header class="entry-head"><div class="heading">'
        f'<h3>{heading}</h3>{role_html}</div>{date_html}</header>{lead}{bullets}</article>'
    )


def section_html(key, value):
    section = as_object(value, key)
    title = text(section.get("title"), key + ".title")
    entries = as_list(section.get("entries"), key + ".entries")
    if not entries:
        return ""
    body = "\n".join(entry_html(x, f"{key}.entries[{i}]") for i, x in enumerate(entries))
    return f'<section class="block {key}"><h2>{title}</h2><div class="entries">{body}</div></section>'


def identity_html(name, data):
    contacts = []
    for i, row in enumerate(as_list(data, "contacts")):
        row = as_object(row, f"contacts[{i}]")
        label = text(row.get("label"), f"contacts[{i}].label")
        value = text(row.get("value"), f"contacts[{i}].value")
        contacts.append(f'<li><span class="label">{label}</span> <span class="value">{value}</span></li>')
    info = '<ul class="contacts">' + "".join(contacts) + "</ul>" if contacts else ""
    return f'<header class="identity"><h1>{name}</h1>{info}</header>'


def columns(primary, secondary=""):
    if not primary:
        primary, secondary = secondary, ""
    if not primary:
        return ""
    aside = f'<div class="secondary">{secondary}</div>' if secondary else ""
    return f'<div class="columns"><div class="primary">{primary}</div>{aside}</div>'


def build(data, theme):
    data = as_object(data, "document")
    name = text(data.get("display_name"), "display_name")
    header = identity_html(name, data.get("contacts", []))
    sections = as_object(data.get("sections"), "sections")
    if set(sections) - set(SECTIONS):
        raise ValueError("unknown section keys: " + ", ".join(sorted(set(sections) - set(SECTIONS))))
    parts = {k: section_html(k, sections[k]) if k in sections else "" for k in SECTIONS}
    if not any(parts.values()):
        raise ValueError("include at least one section with an entry")
    if theme == "swiss":
        # Carry a longer work history into the wide column on the second sheet.
        work = sections.get("experience", {"entries": []})
        work_rows = work.get("entries", [])
        first_work = parts["experience"]
        more_work = ""
        if len(work_rows) > 3:
            first_work = section_html("experience", {**work, "entries": work_rows[:3]})
            continued = {**work, "title": work["title"] + "（续）", "entries": work_rows[3:]}
            more_work = section_html("experience", continued)
        first = columns(first_work, parts["education"] + parts["skills"])
        second = columns(more_work + parts["projects"], parts["activities"])
    else:
        first = columns(parts["education"] + parts["experience"])
        support = parts["skills"] + parts["activities"]
        second = columns(parts["projects"]) + (f'<div class="support">{support}</div>' if support else "")
    if not first:
        first, second = second, ""
    pages = [f'<div class="sheet page-one">{header}{first}</div>']
    if second:
        pages.append(f'<div class="sheet page-two">{second}</div>')
    # Styles come exclusively from the named local files shipped with this script.
    css = "\n".join((HERE / f"{name}.css").read_text(encoding="utf-8") for name in ("base", theme))
    return (
        '<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{name}</title><style>{css}</style></head><body><main>'
        + "\n".join(pages) + "</main></body></html>\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", required=True, choices=THEMES)
    parser.add_argument("--source", type=Path, default=HERE / "library.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.out.suffix.lower() not in {".html", ".htm"} or args.out.resolve() == args.source.resolve():
            raise ValueError("choose a separate .html output file")
        result = build(json.loads(args.source.read_text(encoding="utf-8-sig")), args.layout)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as staging:
            staged = Path(staging) / "preview.html"
            staged.write_text(result, encoding="utf-8")
            staged.replace(args.out)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
