#!/usr/bin/env python3
"""Print a local HTML file to PDF using an installed Chromium-based browser."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def browser_candidates():
    if sys.platform == "darwin":
        apps = (
            ("Google Chrome.app", "Google Chrome"),
            ("Chromium.app", "Chromium"),
            ("Microsoft Edge.app", "Microsoft Edge"),
        )
        for folder in (Path("/Applications"), Path.home() / "Applications"):
            for bundle, name in apps:
                yield folder / bundle / "Contents" / "MacOS" / name
    elif sys.platform == "win32":
        import winreg

        for name in ("chrome.exe", "msedge.exe", "chromium.exe"):
            key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + name
            for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                try:
                    with winreg.OpenKey(root, key) as entry:
                        value, _ = winreg.QueryValueEx(entry, None)
                    yield Path(os.path.expandvars(value.strip('"')))
                except OSError:
                    continue

        for env in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
            if os.environ.get(env):
                folder = Path(os.environ[env])
                yield folder / "Google/Chrome/Application/chrome.exe"
                yield folder / "Microsoft/Edge/Application/msedge.exe"
                yield folder / "Chromium/Application/chrome.exe"
    else:
        for path in ("/opt/google/chrome/chrome", "/opt/microsoft/msedge/msedge",
                     "/snap/bin/chromium"):
            yield Path(path)

    for command in ("google-chrome", "google-chrome-stable", "chromium",
                    "chromium-browser", "microsoft-edge", "microsoft-edge-stable",
                    "chrome", "msedge"):
        path = shutil.which(command)
        if path:
            yield Path(path)


def select_browser(requested):
    if requested:
        path = Path(requested).expanduser()
        if sys.platform == "darwin" and path.is_dir() and path.suffix == ".app":
            path = path / "Contents" / "MacOS" / path.stem
        elif not path.is_file():
            command = shutil.which(requested)
            if not command:
                raise ValueError("browser not found: " + requested)
            path = Path(command)
        candidates = (path,)
    else:
        candidates = browser_candidates()

    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            # Keep the launcher name intact (some package managers use symlinks).
            return path.absolute()
    if requested:
        raise ValueError("browser is not executable: " + requested)
    raise ValueError("could not find Chrome, Chromium or Edge; use --browser PATH")


def check_pdf(path):
    """Reject an incomplete browser output before replacing the destination."""
    if not path.is_file():
        raise ValueError("browser did not create a PDF")
    with path.open("rb") as stream:
        if not stream.read(8).startswith(b"%PDF-"):
            raise ValueError("browser output has no PDF header")
        size = stream.seek(0, os.SEEK_END)
        stream.seek(max(0, size - 4096))
        trailer = re.search(rb"startxref\s+(\d+)\s+%%EOF\s*\Z", stream.read())
        if not trailer:
            raise ValueError("browser output has no complete PDF trailer")
        offset = int(trailer.group(1))
        if offset >= size:
            raise ValueError("invalid PDF cross-reference offset")
        stream.seek(offset)
        if not re.match(rb"(?:xref\b|\d+\s+\d+\s+obj\b)", stream.read(64)):
            raise ValueError("invalid PDF cross-reference target")


def print_pdf(source, destination, browser, timeout):
    source = source.expanduser().resolve(strict=True)
    destination = destination.expanduser().absolute()
    if not source.is_file():
        raise ValueError("input must be a regular HTML file")
    if destination.suffix.lower() != ".pdf":
        raise ValueError("output filename must end in .pdf")
    if destination.exists() and source.samefile(destination):
        raise ValueError("input and output refer to the same file")
    if destination.is_dir():
        raise ValueError("output is a directory")
    destination.parent.mkdir(parents=True, exist_ok=True)

    # Stage on the same filesystem so that committing a successful print is atomic.
    with tempfile.TemporaryDirectory(prefix=".html-print-", dir=destination.parent) as stage:
        result = Path(stage) / "rendered.pdf"
        with tempfile.TemporaryDirectory(prefix="html-print-profile-") as profile:
            command = [
                str(browser), "--headless", "--no-first-run",
                "--no-default-browser-check", "--disable-extensions",
                "--disable-background-networking", "--no-pdf-header-footer",
                "--print-to-pdf-no-header", "--user-data-dir=" + profile,
                "--print-to-pdf=" + str(result), source.as_uri(),
            ]
            process = subprocess.run(command, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                     timeout=timeout, check=False)
            if process.returncode:
                detail = process.stderr.decode("utf-8", errors="replace").strip()
                raise ValueError("browser exited with code {}\n{}".format(
                    process.returncode, detail[-1500:]).rstrip())
        check_pdf(result)
        os.replace(result, destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="local HTML file")
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument("destination", nargs="?", type=Path, metavar="OUTPUT.pdf")
    output.add_argument("-o", "--output", type=Path, help="output PDF file")
    parser.add_argument("--browser", help="browser executable, command name, or macOS app")
    parser.add_argument("--timeout", type=int, default=90,
                        help="maximum browser run time in seconds (default: 90)")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be a positive integer")
    try:
        path = print_pdf(args.input, args.output or args.destination,
                         select_browser(args.browser), args.timeout)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print("print_pdf: " + str(exc), file=sys.stderr)
        return 1
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
