# Feedback: setup and use

The **"Something missing or wrong?"** box at the bottom of every page has a **Tell us** button. It opens a Notion form, and every answer becomes a row in the **Website feedback** database in Notion (under "How2Vienna things to do"). There's nothing to host and no code to run.

## Turn it on (about 3 minutes, once, in the Notion app)

1. Open the **Website feedback** database in Notion and click the **Something missing or wrong?** form tab.
2. **Add the questions.** The form starts with only the main text question. Click **+ Add question** and pick each of these existing properties, in this order:
   - What is it about?
   - Which page were you on?
   - Hardest part of settling in Vienna
   - How long have you lived in Vienna?
   - Email
   - You may contact me about this feedback

   Mark **"What's missing, wrong or confusing?"** as required. Leave the others optional.
3. **Make it public.** Click **Share form** and set it to **Anyone with the link**. Keep submissions anonymous so visitors don't need a Notion account.
4. Copy the form link and paste it into `FEEDBACK_FORM_URL` at the top of `build.py`. Then run `python3 build.py`, commit and push.

Until step 4, the box shows the same text as before, with no button.

## Working with the feedback

- **Inbox** view: new answers arrive under **New**. Drag a card to **Read**, **Done** or **Not actionable**, and write in **Notes**.
- **By page** view: a chart of how much feedback each page gets and what kind.
- Filter **What is it about? = Got stuck or had a problem in Vienna** and read the **Hardest part of settling in Vienna** column. These answers are the best source of new pages, because they show problems people didn't know to ask about.
- Ask Claude to read the database through the Notion connection and summarise the main themes.
- In Notion you can also switch on a notification for new form responses.

## Privacy

The box has a "How we use your feedback" note: answers are stored in Notion and seen only by the team, no account or name is needed, email is optional, and people can ask for deletion. Delete a row when someone asks. This is general information, not legal advice.
