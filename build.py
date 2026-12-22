#!/usr/bin/env python3
"""Build the How2Vienna static site.

Reads every content/*.md page (a small metadata header, then Markdown with a
few extra blocks carried over from Notion) and writes a static site to docs/,
which GitHub Pages serves.

Extra blocks supported in the Markdown:
  <callout icon="⚡" color="blue_bg"> ... </callout>   highlighted box
  <columns><column> ... </column></columns>          side-by-side columns
  <steps> one step per line </steps>                 numbered flow
  <children />                                       cards for sub-pages
  <facts> :: icon Title / text / → slug </facts>     "Did you know?" facts
  - [ ] item                                         checklist item

Usage:  python3 build.py
"""

import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

import markdown

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
STATIC = ROOT / "static"
OUT = ROOT / "docs"

SITE_NAME = "How2Vienna"
TAGLINE = "Everything Vienna, in one place — for people who just arrived."
# Paste your survey link here (e.g. a forms.gle link) to show the feedback box.
SURVEY_URL = ""
# Paste the Google Apps Script web-app URL here (see feedback/README.md) to turn on
# the feedback forms. Every answer is then saved as a row in your Google Sheet.
FEEDBACK_URL = "https://script.google.com/macros/s/AKfycbzz5JtgLUW7f25ZNI7SmcngvoLLtM-S6zskkcrVPQrUYN7gf75ye4cgEq59wYe4WE95ug/exec"
# Optional: an address people can write to, e.g. to ask for their feedback to be deleted.
CONTACT_EMAIL = ""

SECTIONS = [
    ("Residence & paperwork", "🪪", "Permits, renewals, long-term stay and citizenship."),
    ("Housing", "🏠", "Finding a place, your rights as a tenant, and picking a district."),
    ("Work & money", "💼", "Jobs, internships, bank accounts and taxes."),
    ("Daily life", "🚇", "Getting around, phone plans and where to shop."),
    ("Health", "🩺", "Doctors, pharmacies, hospitals, refunds and mental health support."),
    ("Social life", "🤝", "Meeting people, culture, sport, food and the seasons."),
]

# Suggested order for someone who just arrived.
FIRST_STEPS = [
    ("accommodation-resources", "Find a place to live", "Residences fill up weeks before term."),
    ("renting-and-tenant-rights", "Register your address", "Meldezettel within 3 working days of moving in."),
    ("bank-accounts", "Open a bank account", "Bring passport, permit and Meldezettel."),
    ("sim-cards-and-mobile-coverage", "Get an Austrian SIM", "Register your prepaid SIM with photo ID."),
    ("decoding-public-transport", "Buy your transport pass", "Under 26: Annual Youth Pass from €294."),
    ("meet-new-people-in-vienna", "Meet people", "One recurring activity + one social event."),
]


# ---------------------------------------------------------------- loading

def load_pages():
    pages = []
    for path in sorted(CONTENT.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        head, _, body = raw.partition("\n---\n")
        meta = {}
        for line in head.splitlines():
            if ":" in line:
                key, _, value = line.partition(":")
                meta[key.strip()] = value.strip()
        meta["slug"] = path.stem
        meta["order"] = int(meta.get("order", 99))
        meta["parent"] = meta.get("parent") or None
        meta["body"] = body
        pages.append(meta)
    return pages


# ---------------------------------------------------------------- facts

FACTS_PAGE = "did-you-know"


def parse_facts(body):
    """Facts live in a <facts> block: each starts with ':: icon Title',
    then Markdown text, and optionally '→ slug' for a related guide."""
    m = re.search(r"<facts>\n(.*?)\n</facts>", body, re.S)
    if not m:
        return []
    facts = []
    for chunk in re.split(r"^:: ", m.group(1), flags=re.M):
        chunk = chunk.strip()
        if not chunk:
            continue
        head, _, rest = chunk.partition("\n")
        icon, _, title = head.strip().partition(" ")
        link = None
        lines = []
        for line in rest.splitlines():
            if line.startswith("→ "):
                link = line[2:].strip()
            else:
                lines.append(line)
        facts.append({"icon": icon, "title": title.strip(), "md": "\n".join(lines).strip(), "link": link})
    return facts


def fact_html(md_text):
    out = markdown.markdown(md_text, extensions=MD_EXT)
    out = re.sub(r'<a href="([^"]+)">\[(\d+)\]</a>',
                 r'<sup class="ref"><a href="\1" title="Source \2">\2</a></sup>', out)
    return re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', out)


def facts_for_home(pages_by_slug):
    page = pages_by_slug.get(FACTS_PAGE)
    if not page:
        return []
    items = []
    for i, f in enumerate(parse_facts(page["body"]), 1):
        text = fact_html(f["md"])
        text = re.sub(r'<sup class="ref">.*?</sup>', "", text)
        items.append({"i": f["icon"], "t": f["title"], "h": text, "u": f"{FACTS_PAGE}.html#fact-{i}"})
    return items


# ---------------------------------------------------------------- rendering

MD_EXT = ["tables", "sane_lists", "attr_list"]


def slugify(text):
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"[\s_]+", "-", text).strip("-")
    return text or "section"


class Renderer:
    """Renders one page; custom blocks are rendered separately and slotted in."""

    def __init__(self, pages_by_slug, page):
        self.pages_by_slug = pages_by_slug
        self.page = page
        self.slots = {}
        self.headings = []

    def slot(self, html_text):
        key = f"SLOT{len(self.slots)}X"
        self.slots[key] = html_text
        return f"\n\n{key}\n\n"

    def md(self, text):
        text = self.blocks(text)
        text = re.sub(r"^(\s*)- \[ \] ", r"\1- <span class='box'></span>", text, flags=re.M)
        text = re.sub(r"^(\s*)- \[x\] ", r"\1- <span class='box done'></span>", text, flags=re.M)
        out = markdown.markdown(text, extensions=MD_EXT)
        return out

    def blocks(self, text):
        callout = re.compile(
            r'<callout icon="([^"]*)" color="([^"]*)">\n?(.*?)\n?</callout>', re.S)
        text = callout.sub(lambda m: self.slot(
            f'<aside class="callout c-{m.group(2).replace("_bg", "")}">'
            f'<span class="callout-icon" aria-hidden="true">{m.group(1)}</span>'
            f'<div class="callout-body">{self.md(m.group(3))}</div></aside>'), text)

        columns = re.compile(r"<columns>(.*?)</columns>", re.S)

        def cols(m):
            inner = re.findall(r"<column>(.*?)</column>", m.group(1), re.S)
            parts = "".join(f'<div class="col">{self.md(c)}</div>' for c in inner)
            return self.slot(f'<div class="columns n{len(inner)}">{parts}</div>')

        text = columns.sub(cols, text)

        steps = re.compile(r"<steps>\n(.*?)\n</steps>", re.S)

        def flow(m):
            items = [s.strip() for s in m.group(1).splitlines() if s.strip()]
            lis = "".join(
                f'<li><span class="step-n">{i}</span><span>{markdown.markdown(s)[3:-4]}</span></li>'
                for i, s in enumerate(items, 1))
            return self.slot(f'<ol class="flow">{lis}</ol>')

        text = steps.sub(flow, text)

        if "<facts>" in text:
            facts = parse_facts(text)

            def grid(_m):
                cards = []
                for i, f in enumerate(facts, 1):
                    more = ""
                    rel = self.pages_by_slug.get(f["link"]) if f["link"] else None
                    if rel:
                        more = (f'<a class="fact-more" href="{rel["slug"]}.html">'
                                f'Related guide: {esc(rel["title"])} →</a>')
                    cards.append(
                        f'<article class="fact" id="fact-{i}">'
                        f'<span class="fact-i" aria-hidden="true">{f["icon"]}</span>'
                        f'<h3 class="fact-t">{esc(f["title"])}</h3>'
                        f'<div class="fact-b">{markdown.markdown(f["md"], extensions=MD_EXT)}</div>{more}</article>')
                return self.slot('<div class="facts">' + "".join(cards) + "</div>")

            text = re.sub(r"<facts>\n.*?\n</facts>", grid, text, flags=re.S)
        text = text.replace("<children />", self.slot(self.children_cards()))
        return text

    def children_cards(self):
        kids = sorted((p for p in self.pages_by_slug.values()
                       if p["parent"] == self.page["slug"]), key=lambda p: p["order"])
        return '<div class="cards">' + "".join(card(k) for k in kids) + "</div>"

    def render(self):
        out = self.md(self.page["body"])
        # Slots can contain slots (a callout inside a column): resolve repeatedly.
        for _ in range(5):
            for key, value in self.slots.items():
                out = out.replace(f"<p>{key}</p>", value).replace(key, value)
        out = self.post(out)
        return out

    def post(self, out):
        # Numbered citations "[1]" -> small superscript links.
        out = re.sub(r'<a href="([^"]+)">\[(\d+)\]</a>',
                     r'<sup class="ref"><a href="\1" title="Source \2">\2</a></sup>', out)
        # External links open in a new tab.
        out = re.sub(r'<a href="(https?://[^"]+)"',
                     r'<a href="\1" target="_blank" rel="noopener"', out)
        # Wrap tables so they scroll on phones.
        out = out.replace("<table>", '<div class="table-wrap"><table>').replace(
            "</table>", "</table></div>")
        # Checklists.
        out = re.sub(r"<ul>(\s*<li><span class='box)", r"<ul class='checklist'>\1", out)

        # Heading ids + table of contents (h1 in Notion = section heading here, so shift down).
        seen = set()

        def head(m):
            level, text = int(m.group(1)), m.group(2)
            new_level = 2 if level == 1 else (3 if level in (2, 3) else 4)
            hid = slugify(text)
            base, n = hid, 2
            while hid in seen:
                hid, n = f"{base}-{n}", n + 1
            seen.add(hid)
            if new_level == 2:
                self.headings.append((hid, re.sub(r"<[^>]+>", "", text)))
            return f'<h{new_level} id="{hid}">{text}</h{new_level}>'

        out = re.sub(r"<h([1-4])>(.*?)</h\1>", head, out)
        return out


# ---------------------------------------------------------------- templates

def esc(s):
    return html.escape(s, quote=True)


def card(p):
    return (f'<a class="card" href="{p["slug"]}.html">'
            f'<span class="card-icon" aria-hidden="true">{p.get("icon", "")}</span>'
            f'<span class="card-title">{esc(p["title"])}</span>'
            f'<span class="card-text">{esc(p.get("summary", ""))}</span></a>')


def nav_tree(pages, current_slug=None):
    parts = ['<nav class="side-nav" aria-label="All guides">']
    for name, icon, _ in SECTIONS:
        tops = sorted((p for p in pages if p["section"] == name and not p["parent"]),
                      key=lambda p: p["order"])
        if not tops:
            continue
        parts.append(f'<p class="nav-section">{icon} {esc(name)}</p><ul>')
        for p in tops:
            kids = sorted((k for k in pages if k["parent"] == p["slug"]), key=lambda k: k["order"])
            cls = ' class="active"' if p["slug"] == current_slug else ""
            parts.append(f'<li><a{cls} href="{p["slug"]}.html">{esc(p["title"])}</a>')
            if kids:
                parts.append('<ul class="sub">')
                for k in kids:
                    kc = ' class="active"' if k["slug"] == current_slug else ""
                    parts.append(f'<li><a{kc} href="{k["slug"]}.html">{esc(k["title"])}</a></li>')
                parts.append("</ul>")
            parts.append("</li>")
        parts.append("</ul>")
    parts.append("</nav>")
    return "".join(parts)


def layout(title, body, description="", page_class=""):
    full_title = SITE_NAME if title == SITE_NAME else f"{title} · {SITE_NAME}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description or TAGLINE)}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description or TAGLINE)}">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/style.css">
</head>
<body class="{page_class}">
<a class="skip" href="#main">Skip to content</a>
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="index.html"><span class="brand-mark" aria-hidden="true"></span>How2Vienna</a>
    <div class="top-actions">
      <a class="top-link" href="contact.html"><span class="tl-long">Contact &amp; feedback</span><span class="tl-short">Contact</span></a>
      <button class="menu-btn" aria-expanded="false" aria-controls="drawer">Guides</button>
    </div>
  </div>
</header>
{body}
<footer class="footer">
  <div class="footer-inner">
    <p><strong>How2Vienna</strong> — a community guide for internationals in Vienna. <a href="contact.html">Contact &amp; feedback</a> · <a href="contact.html#privacy">Privacy</a></p>
    <p class="muted">General information, not legal, tax or medical advice. Rules and prices change: always check the official source linked on each page. {"Guide reviewed 18 December 2026" if title == "Mental health resources" else "Content last researched October 2026"}; site built {date.today():%d %B %Y}.</p>
  </div>
</footer>
<script src="assets/search-index.js"></script>
{'<script src="assets/facts.js"></script>' if title == SITE_NAME else ""}
<script src="assets/site.js"></script>
<script src="assets/feedback.js"></script>
</body>
</html>
"""


def page_html(p, pages, by_slug):
    r = Renderer(by_slug, p)
    content = r.render()

    crumbs = [f'<a href="index.html">Home</a>', f'<span>{esc(p["section"])}</span>']
    if p["parent"]:
        par = by_slug[p["parent"]]
        crumbs.insert(2, f'<a href="{par["slug"]}.html">{esc(par["title"])}</a>')

    toc = ""
    if len(r.headings) > 2:
        items = "".join(f'<li><a href="#{h}">{esc(t)}</a></li>' for h, t in r.headings)
        toc = f'<nav class="toc" aria-label="On this page"><p>On this page</p><ul>{items}</ul></nav>'

    if toc:
        i2 = content.find("<h2")
        content = content[:i2] + toc + content[i2:] if i2 >= 0 else toc + content

    # Previous / next in reading order.
    order = reading_order(pages)
    i = order.index(p["slug"])
    prev_p = by_slug[order[i - 1]] if i > 0 else None
    next_p = by_slug[order[i + 1]] if i + 1 < len(order) else None
    pn = '<nav class="prevnext">'
    if prev_p:
        pn += f'<a class="prev" href="{prev_p["slug"]}.html"><span>Previous</span>{esc(prev_p["title"])}</a>'
    else:
        pn += "<span></span>"
    if next_p:
        pn += f'<a class="next" href="{next_p["slug"]}.html"><span>Next</span>{esc(next_p["title"])}</a>'
    pn += "</nav>"

    body = f"""
<div class="page-wrap">
  <aside class="drawer" id="drawer">{nav_tree(pages, p["slug"])}</aside>
  <main id="main" class="article">
    <div class="crumbs">{" <span class='sep'>/</span> ".join(crumbs)}</div>
    <header class="article-head">
      <span class="article-icon" aria-hidden="true">{p.get("icon", "")}</span>
      <h1>{esc(p["title"])}</h1>
      <p class="lede">{esc(p.get("summary", ""))}</p>
    </header>
    <div class="prose">{content}</div>
    {feedback_box(p["title"])}
    {pn}
  </main>
</div>"""
    return layout(p["title"], body, p.get("summary", ""), "is-article")


TOPICS = [
    ("problem", "I got stuck or had a problem in Vienna"),
    ("missing", "Something is missing from the site"),
    ("wrong", "Something is wrong or out of date"),
    ("idea", "An idea for the site"),
    ("other", "Something else"),
]
TIME_IN_VIENNA = ["Not in Vienna yet", "Less than 3 months", "3–12 months", "1–3 years", "More than 3 years"]


def feedback_form(context, full=False):
    """The feedback form. `context` names the page it was sent from."""
    topics = "".join(f'<option value="{v}">{esc(t)}</option>' for v, t in TOPICS)
    times = "".join(f'<option>{esc(t)}</option>' for t in TIME_IN_VIENNA)
    uid = "c" if full else "p"
    hardest = f"""
    <label class="fb-field"><span>What has been the hardest part of settling in Vienna so far? <span class="fb-opt">(optional)</span></span>
      <textarea name="hardest" rows="3" maxlength="3000" placeholder="Paperwork, finding a flat, making friends, the language, a doctor…"></textarea></label>""" if full else ""
    return f"""<form class="fb-form" data-endpoint="{esc(FEEDBACK_URL)}" data-context="{esc(context)}" novalidate>
    <label class="fb-field"><span>What is it about?</span>
      <select name="topic">{topics}</select></label>
    <label class="fb-field"><span>Tell us more</span>
      <textarea name="message" rows="5" maxlength="5000" required placeholder="What were you trying to do? What took longer than it should have? What do you wish someone had told you?"></textarea></label>{hardest}
    <label class="fb-field"><span>How long have you lived in Vienna? <span class="fb-opt">(optional)</span></span>
      <select name="time_in_vienna"><option value="">Prefer not to say</option>{times}</select></label>
    <label class="fb-field"><span>Email <span class="fb-opt">(optional, only if you'd like a reply)</span></span>
      <input type="email" name="email" maxlength="200" autocomplete="email" placeholder="you@example.com"></label>
    <label class="fb-check"><input type="checkbox" name="contact_ok" value="yes"> You may contact me about this feedback. Without this tick, we don't keep your email.</label>
    <label class="fb-hp" aria-hidden="true">Leave this empty <input type="text" name="website" tabindex="-1" autocomplete="off"></label>
    <div class="fb-actions"><button type="submit" class="btn fb-send">Send feedback</button>
      <span class="fb-status" role="status" aria-live="polite"></span></div>
    <p class="fb-small fb-consent"><strong>Your consent:</strong> by sending this form, you agree that How2Vienna collects and stores the information you enter, and uses it to improve this guide and, if you leave your email, to get back to you. Please don't include health details or document numbers. <a href="contact.html#privacy">How we handle your feedback</a></p>
  </form>"""


def feedback_box(context):
    survey = (f'<a class="btn btn-ghost" href="{esc(SURVEY_URL)}" target="_blank" rel="noopener">Take the 5-minute survey</a>'
              if SURVEY_URL else "")
    if not FEEDBACK_URL:
        return f"""<section class="feedback">
  <h2>Something missing or wrong?</h2>
  <p>Tell us the moment you felt lost, what took longer than it should have, or what you wish someone had told you. That's how this guide decides what to cover next.</p>
  {survey}
</section>"""
    return f"""<section class="feedback" id="feedback">
  <h2>Something missing or wrong?</h2>
  <p>Tell us the moment you felt lost, what took longer than it should have, or what you wish someone had told you. That's how this guide decides what to cover next.</p>
  {feedback_form(context)}
  <div class="fb-rate" data-context="{esc(context)}" data-endpoint="{esc(FEEDBACK_URL)}">
    <span class="fb-rate-q">Or just tell us: was this page helpful?</span>
    <button type="button" data-rating="yes">👍 Yes</button>
    <button type="button" data-rating="partly">🤔 Partly</button>
    <button type="button" data-rating="no">👎 No</button>
    <span class="fb-rate-status" role="status" aria-live="polite"></span>
    <p class="fb-small fb-rate-note">By clicking, you agree that we store your rating and the page name.</p>
  </div>
  {survey}
</section>"""


def contact_html():
    mail = (f' You can also write to <a href="mailto:{esc(CONTACT_EMAIL)}">{esc(CONTACT_EMAIL)}</a>.'
            if CONTACT_EMAIL else "")
    delete = (f'email <a href="mailto:{esc(CONTACT_EMAIL)}">{esc(CONTACT_EMAIL)}</a>'
              if CONTACT_EMAIL else 'send a message through this form with the word "delete", the date you wrote and what you wrote about')
    if FEEDBACK_URL:
        form = feedback_form("Contact page", full=True)
    else:
        form = '<p class="fb-off">The feedback form is being set up. Please check back soon.</p>'
    survey = (f'<p>Have 5 minutes? <a href="{esc(SURVEY_URL)}" target="_blank" rel="noopener">Take our survey</a>.</p>'
              if SURVEY_URL else "")
    body = f"""
<main id="main" class="contact-page">
  <div class="wrap narrow">
    <div class="crumbs"><a href="index.html">Home</a> <span class='sep'>/</span> <span>Contact &amp; feedback</span></div>
    <header class="article-head">
      <span class="article-icon" aria-hidden="true">💬</span>
      <h1>Contact &amp; feedback</h1>
      <p class="lede">How2Vienna is built by and for people new to Vienna. Your stories decide what we write next.</p>
    </header>
    <div class="prose">
      <p>Tell us anything: a page that confused you, something that's out of date, a problem you hit in Vienna that no guide covers, or an idea. Small things count too, like the form you didn't understand or the office that sent you somewhere else.{mail}</p>
      {survey}
      <div class="contact-card">{form}</div>

      <h2 id="privacy">How we handle your feedback</h2>
      <ul>
        <li><strong>What we store:</strong> what you type in the form, the page you sent it from, and the date and time. If you rate a page, we store the rating and the page.</li>
        <li><strong>Email:</strong> optional. We keep it only if you tick “You may contact me”, and only use it to reply about your feedback.</li>
        <li><strong>What we don't store:</strong> your IP address. The form sets no cookies and uses no tracking.</li>
        <li><strong>Where it goes:</strong> into a Google Sheet that only the How2Vienna team can open. Google stores this data for us, and its servers may be outside the EU.</li>
        <li><strong>What we use it for:</strong> to fix and extend this guide. We may quote feedback without names when we explain changes.</li>
        <li><strong>Deleting it:</strong> to have your feedback removed, {delete}.</li>
      </ul>
      <p>Please don't send health details, document or account numbers through the form.</p>
    </div>
  </div>
</main>"""
    return layout("Contact & feedback", body, "Send feedback, report a problem or suggest a topic for How2Vienna.", "is-contact")


def reading_order(pages):
    order = []
    for name, _, _ in SECTIONS:
        tops = sorted((p for p in pages if p["section"] == name and not p["parent"]),
                      key=lambda p: p["order"])
        for t in tops:
            order.append(t["slug"])
            kids = sorted((k for k in pages if k["parent"] == t["slug"]), key=lambda k: k["order"])
            order.extend(k["slug"] for k in kids)
    return order


def did_you_know_box(by_slug):
    facts = facts_for_home(by_slug)
    if not facts:
        return ""
    f = facts[0]
    return f"""
  <section class="dyk" aria-labelledby="dyk-h">
    <div class="wrap">
      <div class="dyk-card">
        <div class="dyk-top"><h2 id="dyk-h">Did you know?</h2>
          <button type="button" class="dyk-next" id="dyk-next" hidden>Another one ↻</button></div>
        <div id="dyk-fact" aria-live="polite">
          <p class="dyk-title"><span aria-hidden="true">{f["i"]}</span> {esc(f["t"])}</p>
          <div class="dyk-text">{f["h"]}</div>
          <a class="dyk-more" href="{f["u"]}">Read more</a>
        </div>
        <a class="dyk-all" href="{FACTS_PAGE}.html">All {len(facts)} facts →</a>
      </div>
    </div>
  </section>"""


def index_html(pages, by_slug):
    sections = []
    for name, icon, blurb in SECTIONS:
        tops = sorted((p for p in pages if p["section"] == name and not p["parent"]),
                      key=lambda p: p["order"])
        if not tops:
            continue
        cards = "".join(card(p) for p in tops)
        sid = slugify(name)
        sections.append(f"""
<section class="home-section" id="{sid}">
  <div class="home-section-head">
    <h2><span aria-hidden="true">{icon}</span> {esc(name)}</h2>
    <p>{esc(blurb)}</p>
  </div>
  <div class="cards">{cards}</div>
</section>""")

    steps = "".join(
        f'<li><a href="{s}.html"><span class="step-n">{i}</span>'
        f'<span class="step-t"><strong>{esc(t)}</strong><span>{esc(d)}</span></span></a></li>'
        for i, (s, t, d) in enumerate(FIRST_STEPS, 1) if s in by_slug)

    chips = "".join(
        f'<a class="chip" href="#{slugify(n)}">{i} {esc(n)}</a>' for n, i, _ in SECTIONS)

    body = f"""
<main id="main">
  <section class="hero">
    <div class="hero-inner">
      <p class="eyebrow">Servus! Welcome to Vienna.</p>
      <h1>The guide you wish you'd had <em>before</em> you landed.</h1>
      <p class="hero-sub">Bureaucracy, housing, work, money, health and social life — explained in plain English, with official sources for every step.</p>
      <div class="search">
        <label for="q" class="sr-only">Search the guide</label>
        <input id="q" type="search" placeholder="Search: Meldezettel, Blue Card, tax refund, opera…" autocomplete="off">
        <div id="results" class="results" role="listbox" hidden></div>
      </div>
      <div class="chips">{chips}</div>
    </div>
  </section>

  <section class="first-steps">
    <div class="wrap">
      <h2>Just arrived? Start here</h2>
      <p class="muted">The first weeks, in the order most people need them.</p>
      <ol class="steps-grid">{steps}</ol>
    </div>
  </section>
{did_you_know_box(by_slug)}

  <div class="wrap">
    {"".join(sections)}
    {feedback_box("Home page")}
  </div>
</main>"""
    return layout(SITE_NAME, body, TAGLINE, "is-home")


def search_index(pages, by_slug):
    items = []
    for p in pages:
        text = re.sub(r"<[^>]+>", " ", p["body"])
        text = re.sub(r"\[\\\[\d+\\\]\]\([^)]*\)", " ", text)
        text = re.sub(r"\]\([^)]*\)", "]", text)
        text = re.sub(r"^(::|→) ?", " ", text, flags=re.M)
        text = re.sub(r"[#|*\-\[\]`>]+", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        items.append({"t": p["title"], "u": f'{p["slug"]}.html', "i": p.get("icon", ""),
                      "s": p.get("summary", ""), "x": text})
    return "window.H2V_INDEX=" + json.dumps(items, ensure_ascii=False) + ";"


# ---------------------------------------------------------------- main

def main():
    pages = load_pages()
    by_slug = {p["slug"]: p for p in pages}
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for f in STATIC.iterdir():
        shutil.copy(f, OUT / "assets" / f.name)
    (OUT / ".nojekyll").write_text("")
    (OUT / "index.html").write_text(index_html(pages, by_slug), encoding="utf-8")
    (OUT / "contact.html").write_text(contact_html(), encoding="utf-8")
    for p in pages:
        (OUT / f'{p["slug"]}.html').write_text(page_html(p, pages, by_slug), encoding="utf-8")
    (OUT / "assets" / "search-index.js").write_text(search_index(pages, by_slug), encoding="utf-8")
    (OUT / "assets" / "facts.js").write_text(
        "window.H2V_FACTS=" + json.dumps(facts_for_home(by_slug), ensure_ascii=False) + ";", encoding="utf-8")
    print(f"Built {len(pages)} pages + home into {OUT}")


if __name__ == "__main__":
    main()
