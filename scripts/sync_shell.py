#!/usr/bin/env python3
"""Copy Govbot's shared header, mobile drawer and footer into docs/index.html (the dashboard).

Govbot keeps one template for its site shell (docs/theme/header.html + footer.html in
chihacknight/govbot). This page lives on its own address, so every link in the copied shell
points at Govbot by its full address. (Adapted from govbot-public-hearings' scripts/sync_shell.py.)

  python3 scripts/sync_shell.py            # rewrite the blocks in place
  python3 scripts/sync_shell.py --check    # exit 1 if the page has drifted (no writes)
  python3 scripts/sync_shell.py --from DIR # read the templates from a local Govbot checkout

Fail-soft: if Govbot can't be reached the page is left as it is.
"""
import pathlib
import re
import sys
import urllib.request

PAGE = pathlib.Path(__file__).resolve().parents[1] / "docs/index.html"
RAW = "https://raw.githubusercontent.com/chihacknight/govbot/main/docs/theme/"
GOVBOT = "https://getgovbot.org/"

BLOCKS = [
    ("header.html", '<header class="gb-header">', "</header>"),
    ("header.html", '<div class="gb-drawer" data-gb-drawer>', "</div>"),
    ("footer.html", '<footer class="gb-footer">', "</footer>"),
]


def block_re(open_tag, close):
    # The opening tag may gain attributes upstream (role, aria-label), so match up to its ">".
    return re.compile(r"^([ \t]*)" + re.escape(open_tag[:-1]) + r"[^>]*>.*?^\1" + re.escape(close), re.S | re.M)


def load(name, local):
    if local:
        return (pathlib.Path(local) / "docs/theme" / name).read_text()
    req = urllib.request.Request(RAW + name, headers={"User-Agent": "chn-socialmedia-govbot/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")

# This site has its own light/dark switch (dark by default, the page's own script), so
# Govbot's theme menu is swapped for a plain button that Govbot's script doesn't wire.
THEME_MENU = re.compile(r'<div class="gb-theme" data-gb-theme>.*?</div>\s*</div>', re.S)
THEME_BUTTON = ('<div class="gb-theme"><button class="gb-icon-btn" data-site-theme type="button" '
                'aria-label="Switch to light theme" title="Light theme">'
                '<svg data-icon="sun" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
                '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
                '<svg data-icon="moon" style="display:none" width="17" height="17" viewBox="0 0 24 24" fill="none" '
                'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                '<path d="M21 12.8A9 9 0 1111.2 3 7 7 0 0021 12.8z"/></svg></button></div>')


def render(template, open_tag, close, indent):
    body = template[template.index("-->") + 3:]  # drop the template's header comment
    block = block_re(open_tag, close).search(body).group(0)
    block = (block.replace("{HOME}", GOVBOT).replace("{ROOT}", GOVBOT)
             .replace("{DASH}", GOVBOT + "dashboard/"))
    block = THEME_MENU.sub(THEME_BUTTON, block)
    return "\n".join((indent + line) if line else line for line in block.split("\n"))


def main(argv):
    local = argv[argv.index("--from") + 1] if "--from" in argv else None
    try:
        templates = {name: load(name, local) for name in {b[0] for b in BLOCKS}}
    except OSError as e:
        print(f"couldn't read Govbot's shell ({e}); page left as is")
        return 0
    text = orig = PAGE.read_text()
    for name, open_tag, close in BLOCKS:
        m = block_re(open_tag, close).search(text)
        new = render(templates[name], open_tag, close, m.group(1))
        text = text[:m.start()] + new + text[m.end():]
    if text == orig:
        print("in sync")
        return 0
    if "--check" in argv:
        print("dashboard shell out of sync (run python3 scripts/sync_shell.py)")
        return 1
    PAGE.write_text(text)
    print("updated docs/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
