"""Inline markup used by content/*.json.

One rule, three features, no HTML in the JSON:

    [label](https://example.com)   becomes a link
    \\n                             becomes <br>
    \\n\\n                           becomes <br><br> (paragraph break)

Everything else is plain text and is escaped when rendered, so a stray `<` in
your copy shows up as text instead of breaking the page.

import_html.py converts the old HTML into this markup; build.py converts it
back. Both directions live here so they cannot drift apart.
"""

import html
import re

LINK = re.compile(r"\[([^\[\]]+)\]\(([^()\s]+)\)")


def to_markup(fragment):
    """HTML fragment → markup, with entities decoded and attributes dropped."""
    text = re.sub(
        r'<a\s[^>]*href="([^"]*)"[^>]*>(.*?)</a>',
        lambda match: f"[{match.group(2)}]({html.unescape(match.group(1))})",
        fragment,
        flags=re.S,
    )
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def to_markup_block(fragment):
    """HTML fragment → markup with paragraph breaks collapsed to \\n\\n."""
    text = re.sub(r"(?:<br\s*/?>\s*){2,}", "\n\n", fragment, flags=re.I)
    return to_markup(text)


def collapse_breaks(markup):
    text = re.sub(r" *\n{2,} *", "\n\n", markup.strip())
    return re.sub(r" *\n *", "\n", text)


def render(markup):
    """Markup → escaped HTML. Links first, then line breaks on the text parts."""
    out = []
    position = 0
    for match in LINK.finditer(markup):
        # quote=False in text position keeps apostrophes and quotes readable
        out.append(html.escape(markup[position:match.start()], quote=False))
        out.append(
            f'<a href="{html.escape(match.group(2), quote=True)}" '
            f'rel="noopener noreferrer" target="_blank">{html.escape(match.group(1), quote=False)}</a>'
        )
        position = match.end()
    out.append(html.escape(markup[position:], quote=False))
    return "".join(out).replace("\n\n", "<br><br>").replace("\n", "<br>")


def links(markup):
    """Every url in the markup, in order."""
    return [match.group(2) for match in LINK.finditer(markup)]


def strip_links(markup):
    """Markup → plain text (the label only), still escaped."""
    return html.escape(LINK.sub(lambda match: match.group(1), markup), quote=False)
