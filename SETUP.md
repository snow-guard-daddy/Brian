# Home List – Setup (about 15 minutes)

When your wife texts you, your iPhone sends the text to a Google Sheet that belongs to you.
Claude pulls out to-dos, plans and things to remember, and they show up on a live page on your phone.

You need: a Google account, and a Claude API key (console.anthropic.com → API Keys; it costs a few cents a month at this volume).

---

## Part 1 – Google Sheet + script (do this on a computer if you can; a phone works but is fiddly)

1. Go to **sheets.google.com** and create a blank spreadsheet. Name it **Home List**.
2. Menu **Extensions → Apps Script**.
3. Delete what's in `Code.gs` and paste in the contents of `apps-script/Code.gs`.
4. Click **+** next to Files → **HTML** → name it `Page` (exactly). Paste in `apps-script/Page.html`.
5. Click the **gear (Project Settings)** → scroll to **Script Properties** → add:
   | Property | Value |
   |---|---|
   | `ANTHROPIC_API_KEY` | your Claude API key |
   | `SECRET` | any long random string, e.g. `bluefox-7731-river-quiet` |
   | `PARTNER_NAME` | your wife's first name (optional) |
6. Still in Project Settings, set **Time zone** to yours (e.g. America/Denver).
7. Back in the editor, pick `testWithSampleMessage` in the function dropdown → **Run**. Approve the Google permission prompts
   (it'll say "unverified app" – that's your own script; click Advanced → Go to project). You should see items logged, and
   **Messages** and **Items** tabs appear in the sheet. You can delete those test rows afterward.
8. **Deploy → New deployment** → gear → **Web app**:
   - Execute as: **Me**
   - Who has access: **Anyone**   (the SECRET is what keeps it private)
   - Click **Deploy** and copy the **Web app URL** (ends in `/exec`).

Your page link is:
```
<Web app URL>?key=<your SECRET>
```
Open that on your iPhone in Safari → Share → **Add to Home Screen**. Now it's an app icon.

---

## Part 2 – iPhone automation (on your phone)

1. Open **Shortcuts** → **Automation** tab → **+** (New Automation).
2. Choose **Message**.
3. **Sender** → Choose → pick your wife. Leave "Message Contains" blank.
4. Select **Run Immediately** (and turn off "Notify When Run" if you like). Tap **Next**.
5. **New Blank Automation** → add action **Get Contents of URL**:
   - URL: your **Web app URL** (the `/exec` one, no `?key=`)
   - Tap the arrow to expand → Method: **POST**
   - Request Body: **JSON**, add two fields:
     - `key` (Text) → your SECRET
     - `text` (Text) → tap and choose the variable **Shortcut Input** → set it to **Content**
6. Tap **Done**.

Test it: have her send you a text like "can you grab bread tomorrow". Within a few seconds it should appear on the page.

---

## Good to know
- **Only texts from her** go anywhere, and only to your own Google Sheet and the Claude API. Nothing touches her phone.
- iMessage and SMS both work. Photos/voice notes are skipped (text only).
- Tap a checkbox to mark something done. Claude also closes items when she says they're handled ("never mind, I got it").
- The page refreshes itself every 30 seconds.
- If something didn't process (e.g. your API key was out of credit), open Apps Script and run `reprocessPending`.
- **If you change the code**, use Deploy → Manage deployments → edit → Version: New version, so the URL stays the same.
