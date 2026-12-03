"""Shared page chrome for The Circus.

Every block here was lifted from the hand-written pages so that index.html,
cvarci.html and editions/*.html stop carrying nine copies of it. build.py is
the only caller.

Not escaped on purpose: `intro` (footer), `rail_mid` and `body` carry markup
authored in content/*.json; item titles, notes and urls are escaped by build.py
before they reach these functions.
"""

THEME_BOOT = """    <script>
        (function () {
            var d = document.documentElement;
            d.classList.add('js');
            var mode = 'system';
            try { mode = localStorage.getItem('circus-theme') || 'system'; } catch (e) {}
            var dark = mode === 'dark' ||
                (mode === 'system' && window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
            d.setAttribute('data-theme', dark ? 'dark' : 'light');
            d.setAttribute('data-theme-mode', mode);
            window.setTimeout(function () {
                if (!d.hasAttribute('data-js-ready')) { d.classList.remove('js'); }
            }, 2000);
        })();
    </script>"""

MASTHEAD = """            <header class="masthead">
                <svg class="masthead-svg" width="220" height="220" viewBox="0 0 300 300" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">
                    <circle class="masthead-ring masthead-ring--outer" cx="150" cy="150" r="140" stroke-width="3"/>
                    <circle class="masthead-ring masthead-ring--inner" cx="150" cy="150" r="80" stroke-width="2"/>
                    <circle class="masthead-disc" cx="150" cy="150" r="70"/>

                    <g class="spinning-ring">
                        <defs>
                            <path id="topCircle" d="M 30, 150 A 120, 120 0 0, 1 270, 150" fill="none"/>
                            <path id="bottomCircle" d="M 270, 150 A 120, 120 0 0, 1 30, 150" fill="none"/>
                        </defs>

                        <text class="masthead-arc">
                            <textPath href="#topCircle" startOffset="50%" text-anchor="middle"> LONG READ  •  BOOK  •  WATCH  •  APP  •  TECH </textPath>
                        </text>

                        <text class="masthead-arc">
                            <textPath href="#bottomCircle" startOffset="50%" text-anchor="middle"> NEWS  •  ZAGREB  •  CROATIA  •  MISC •  QUOTE </textPath>
                        </text>
                    </g>

                    <g class="wordmark">
                        <text class="masthead-word" x="150" y="145" text-anchor="middle">THE</text>
                        <text class="masthead-word" x="150" y="170" text-anchor="middle">CIRCUS</text>
                    </g>
                </svg>
            </header>"""

RAIL_FOOT = """                    <div class="rail-foot">
                        <button type="button" class="bar-btn" data-search-open aria-haspopup="dialog">SEARCH <kbd>/</kbd></button>
                        <button type="button" class="bar-btn" data-theme-toggle aria-label="Colour theme: auto">AUTO</button>
                    </div>"""


def stream_links(current):
    """EDITIONS / ČVARCI switcher. `current` is "editions", "cvarci" or None."""
    editions_current = ' aria-current="page"' if current == "editions" else ""
    cvarci_current = ' aria-current="page"' if current == "cvarci" else ""
    editions_href = "#editions-archive" if current == "editions" else "index.html#editions-archive"
    return f"""                    <nav class="stream-links" aria-label="The Circus streams">
                        <a href="{editions_href}"{editions_current}>EDITIONS</a>
                        <a href="cvarci.html"{cvarci_current}>ČVARCI</a>
                    </nav>"""


def sprite(symbols):
    """Inline only the <symbol>s the page uses; empty string when it uses none."""
    if not symbols:
        return ""
    inner = "\n".join(symbols)
    return (
        '    <svg class="seal-sprite" aria-hidden="true" focusable="false" '
        'xmlns="http://www.w3.org/2000/svg">\n' + inner + "\n    </svg>\n"
    )


def render_page(
    *,
    base,
    title,
    og_title,
    desc,
    og_desc,
    og_type,
    rail_desc,
    rail_mid,
    colophon,
    body,
    symbols,
    version,
):
    """One full HTML document. `base` is "" for root pages, "../" for editions."""
    rail = "\n".join(part for part in (MASTHEAD, rail_desc, rail_mid, RAIL_FOOT) if part.strip())
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
{THEME_BOOT}
    <meta name="color-scheme" content="light dark">
    <meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
    <meta name="theme-color" content="#0e0e0e" media="(prefers-color-scheme: dark)">
    <title>{title}</title>
    <meta name="description" content="{desc}">
    <link rel="icon" type="image/svg+xml" href="{base}assets/favicon.svg?v={version}">
    <link rel="icon" href="{base}assets/favicon.ico?v={version}" sizes="16x16 32x32 48x48">
    <link rel="apple-touch-icon" href="{base}assets/apple-touch-icon.png?v={version}">
    <link rel="stylesheet" href="{base}assets/styles.css?v={version}">
    <script src="{base}assets/editions.js?v={version}" defer></script>
    <script src="{base}assets/site.js?v={version}" defer></script>

    <meta property="og:type" content="{og_type}">
    <meta property="og:site_name" content="The Circus">
    <meta property="og:title" content="{og_title}">
    <meta property="og:description" content="{og_desc}">
    <meta name="twitter:card" content="summary">
    <meta name="twitter:title" content="{og_title}">
    <meta name="twitter:description" content="{og_desc}">
</head>
<body>

    <a class="skip-link" href="#main">Skip to content</a>

{sprite(symbols)}
    <div class="page">
        <div class="container">
            <div class="shell">
                <aside class="rail">

{rail}
                    <p class="rail-colophon">{colophon}</p>
                </aside>

                <div class="content">

{body}

                </div>
            </div>
        </div>
    </div>

</body>
</html>
"""


def footer(intro, accent):
    return f"""            <footer class="site-footer">
                <p>
                    {intro}<br>
                    <span class="accent">{accent}</span>
                </p>
            </footer>"""
