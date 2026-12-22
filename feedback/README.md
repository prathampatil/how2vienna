# Feedback: setup and use

The **"Something missing or wrong?"** box on every page holds the feedback form and a quick "Was this page helpful?" rating, and there is a full **Contact & feedback** page (`contact.html`). Answers are saved as rows in a Google Sheet that you own. Nothing is stored on GitHub.

## Turn it on (about 5 minutes, once)

1. Create a new Google Sheet, for example "How2Vienna feedback".
2. In the Sheet, open **Extensions → Apps Script**. Delete the sample code and paste in everything from [`Code.gs`](Code.gs). Click **Save**.
3. In the function menu at the top, choose **setup** and click **Run**. Google asks you to authorise the script for your own Sheet: allow it. A **Feedback** tab with column headings appears.
4. Click **Deploy → New deployment**. Under *Select type*, choose **Web app**:
   - *Execute as:* **Me**
   - *Who has access:* **Anyone**
   Click **Deploy** and copy the **Web app URL** (it ends in `/exec`).
5. Put that URL in `FEEDBACK_URL` at the top of `build.py`, run `python3 build.py`, then commit and push.

"Anyone" means anyone can *send* a row to the Sheet. Nobody can read the Sheet unless you share it.

Optional:
- In `Code.gs`, set `NOTIFY_EMAIL` to get an email for every written message, then use **Deploy → Manage deployments → Edit → New version**.
- In `build.py`, set `CONTACT_EMAIL` so people have an address for questions and deletion requests.

If you change `Code.gs` later, publish it as a new version of the same deployment (**Manage deployments → Edit → Version: New version**) so the URL stays the same.

## What lands in the Sheet

| Column | What it holds |
| --- | --- |
| Received | Date and time |
| Kind | `Rating` (a thumbs click) or `Feedback` (a written message) |
| Rating | Yes / Partly / No |
| Topic | Got stuck / problem in Vienna, Something missing, Wrong or out of date, Idea, Other |
| Message | What they wrote |
| Hardest part of settling in | Only asked on the Contact page |
| Time in Vienna | Optional |
| Email (only with consent) | Kept only if they ticked "You may contact me" |
| Page, Page title, Sent from | Where they were |
| Status, Notes | For you: mark rows as New / Read / Done and add notes |

## Using the feedback

- Filter **Kind = Rating** and count Yes/Partly/No per page to see which guides need work.
- Filter **Topic = Got stuck / problem in Vienna** and the **Hardest part** column to find problems people didn't know to ask about. These are the best ideas for new pages.
- Share the Sheet with Claude through the Google Sheets connector and ask for a summary, or for themes across all messages.

## Privacy

The Contact page explains what is stored (no IP addresses, no cookies, email only with consent) and that Google hosts the data. Delete a row when someone asks you to. This is general information, not legal advice.
