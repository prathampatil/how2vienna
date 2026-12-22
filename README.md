# How2Vienna

A one-stop guide for internationals in Vienna, from bureaucracy to housing, work, money, health and social life. Every page links to official or verifiable sources.

**Live site:** https://prathampatil.github.io/how2vienna/ (once GitHub Pages is turned on, see below)

## How it's organised

```
content/   one Markdown file per guide page (this is what you edit)
static/    stylesheet, script and favicon
build.py   turns content/ into the website
docs/      the built website that GitHub Pages serves (don't edit by hand)
```

## Editing a page

1. Open the page in `content/`, for example `content/bank-accounts.md`.
2. The lines above `---` are the page settings:
   - `title` is the page name.
   - `icon` is the emoji shown on the page.
   - `section` is the group on the home page: Residence & paperwork, Housing, Work & money, Daily life, Health or Social life.
   - `parent` is optional and makes the page a sub-page of another one.
   - `order` sets the position within its section.
   - `summary` is the one line shown on cards and in search.
3. Below `---` is normal Markdown, plus a few extra blocks:
   - `<callout icon="⚡" color="blue_bg"> … </callout>` makes a highlighted box. The colours are `blue_bg`, `yellow_bg`, `red_bg`, `orange_bg` and `gray_bg`.
   - `<columns><column> … </column><column> … </column></columns>` puts content side by side.
   - `<steps>` with one step per line, closed by `</steps>`, makes a numbered flow.
   - `<children />` shows cards for the sub-pages.
   - `- [ ] item` makes a checklist item.
   - `<facts> … </facts>` (used on `did-you-know.md`) holds the "Did you know?" facts. Start each fact with a line `:: 💡 Title`, then the text, and optionally a line `→ page-slug` for a related guide. The home page shows one of these at random, so a new fact appears there automatically after you rebuild.
4. Rebuild the site and commit:

```bash
pip install markdown
python3 build.py
git add -A && git commit -m "Update bank accounts page" && git push
```

To add a new page, create a new `.md` file in `content/` with the same header.

## Feedback forms

The "Something missing or wrong?" box on every page holds the feedback form and a quick "Was this page helpful?" rating, and `contact.html` has the full Contact & feedback form plus the privacy note. Answers go into a Google Sheet you own. To switch it on, follow [feedback/README.md](feedback/README.md) and paste the web-app URL into `FEEDBACK_URL` at the top of `build.py`. Until then the pages show the old text box and the Contact page says the form is being set up.

## Survey link

To show a survey button on every page, put your form link in `SURVEY_URL` at the top of `build.py` and rebuild the site.

## Turning on GitHub Pages

Go to the repository's **Settings → Pages**. Under *Build and deployment*, choose **Deploy from a branch**, then branch **main** and folder **/docs**, and save. The site goes live at `https://prathampatil.github.io/how2vienna/` within a minute or two.

## Disclaimer

This guide is general information, not legal, tax or medical advice. Rules and prices change, so always check the official source linked on each page.
