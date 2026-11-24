/**
 * Wife Tracker - Google Apps Script backend.
 *
 * Flow:
 *   iPhone Shortcut (on message from wife) --POST--> doPost()
 *     -> saves message to "Messages" sheet
 *     -> asks Claude to pull out to-dos / plans / things to remember
 *     -> updates "Items" sheet
 *   Phone browser --GET--> doGet() -> live page (Page.html)
 *
 * Script Properties (Project Settings -> Script Properties):
 *   ANTHROPIC_API_KEY  - your Claude API key
 *   SECRET             - any long random string; must match the Shortcut and page link
 *   PARTNER_NAME       - optional, e.g. "Sarah" (used in the prompt)
 */

const MODEL = 'claude-opus-5-5';
const MESSAGES_SHEET = 'Messages';
const ITEMS_SHEET = 'Items';
const ITEM_HEADERS = ['id', 'type', 'title', 'details', 'due', 'status', 'created', 'source'];
const MESSAGE_HEADERS = ['received', 'text', 'processed'];

// ---------- Web endpoints ----------

function doPost(e) {
  let body = {};
  try {
    body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
  } catch (err) {
    return json_({ ok: false, error: 'bad json' });
  }
  if (!checkKey_(body.key)) return json_({ ok: false, error: 'unauthorized' });

  const text = String(body.text || '').trim();
  if (!text) return json_({ ok: false, error: 'empty message' });

  const lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    sheet_(MESSAGES_SHEET, MESSAGE_HEADERS).appendRow([new Date(), text, false]);
    processPending_();
  } finally {
    lock.releaseLock();
  }
  return json_({ ok: true });
}

function doGet(e) {
  const key = e && e.parameter && e.parameter.key;
  if (!checkKey_(key)) {
    return HtmlService.createHtmlOutput('<p style="font-family:sans-serif">Not authorized.</p>');
  }
  const t = HtmlService.createTemplateFromFile('Page');
  t.key = key;
  return t.evaluate()
    .setTitle('Home List')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

// ---------- Called from the page ----------

function getData(key) {
  if (!checkKey_(key)) throw new Error('unauthorized');
  const items = readItems_();
  const msgRows = sheet_(MESSAGES_SHEET, MESSAGE_HEADERS).getDataRange().getValues().slice(1);
  const recent = msgRows.slice(-15).reverse().map(r => ({
    received: r[0] instanceof Date ? r[0].toISOString() : String(r[0]),
    text: String(r[1]),
  }));
  return { items: items, messages: recent, now: new Date().toISOString() };
}

function setStatus(key, id, status) {
  if (!checkKey_(key)) throw new Error('unauthorized');
  if (['open', 'done'].indexOf(status) === -1) throw new Error('bad status');
  const sh = sheet_(ITEMS_SHEET, ITEM_HEADERS);
  const ids = sh.getRange(2, 1, Math.max(sh.getLastRow() - 1, 1), 1).getValues();
  for (let i = 0; i < ids.length; i++) {
    if (String(ids[i][0]) === String(id)) {
      sh.getRange(i + 2, 6).setValue(status);
      return true;
    }
  }
  return false;
}

// ---------- Processing ----------

/** Process every saved message that hasn't been run through Claude yet. */
function processPending_() {
  const sh = sheet_(MESSAGES_SHEET, MESSAGE_HEADERS);
  const rows = sh.getDataRange().getValues();
  for (let i = 1; i < rows.length; i++) {
    if (rows[i][2] === true) continue;
    const received = rows[i][0] instanceof Date ? rows[i][0] : new Date();
    try {
      applyResult_(askClaude_(String(rows[i][1]), received), String(rows[i][1]));
      sh.getRange(i + 1, 3).setValue(true);
    } catch (err) {
      console.error('Processing failed, will retry on next message: ' + err);
      return; // leave unprocessed; the next message (or reprocessPending) retries it
    }
  }
}

/** Run manually from the editor if something failed earlier. */
function reprocessPending() {
  processPending_();
}

function askClaude_(messageText, received) {
  const apiKey = PropertiesService.getScriptProperties().getProperty('ANTHROPIC_API_KEY');
  if (!apiKey) throw new Error('ANTHROPIC_API_KEY script property is not set');
  const partner = PropertiesService.getScriptProperties().getProperty('PARTNER_NAME') || 'my wife';
  const tz = Session.getScriptTimeZone();

  const open = readItems_().filter(it => it.status === 'open')
    .map(it => ({ id: it.id, type: it.type, title: it.title, due: it.due }));

  const system =
    'You help a husband keep track of what ' + partner + ' texts him. ' +
    'Given one new text from her and his current open list, decide what to add or close.\n' +
    '- todo: something she asks him to do or get ("grab milk", "call the plumber").\n' +
    '- event: a plan with a date or time ("dinner with my parents Saturday at 6").\n' +
    '- remember: info worth keeping (sizes, gift ideas, codes, names, preferences).\n' +
    'Resolve relative dates ("tomorrow", "Tuesday") against the received time and give due as ' +
    'YYYY-MM-DD or YYYY-MM-DD HH:MM in 24h local time, or "" if none. ' +
    'Keep titles short and in plain words. Put useful specifics in details. ' +
    'If the text says something on the open list is handled or cancelled, put its id in close_ids. ' +
    'If it changes an open item (new time, extra detail), close the old id and add the updated item. ' +
    'Do not duplicate items already open. Small talk, "love you", or "ok" produce no changes.';

  const user =
    'Received: ' + Utilities.formatDate(received, tz, "EEEE yyyy-MM-dd HH:mm") + ' (' + tz + ')\n' +
    'Open list: ' + JSON.stringify(open) + '\n' +
    'New text from ' + partner + ':\n"""' + messageText + '"""';

  const schema = {
    type: 'object',
    additionalProperties: false,
    required: ['add', 'close_ids'],
    properties: {
      add: {
        type: 'array',
        items: {
          type: 'object',
          additionalProperties: false,
          required: ['type', 'title', 'details', 'due'],
          properties: {
            type: { type: 'string', enum: ['todo', 'event', 'remember'] },
            title: { type: 'string' },
            details: { type: 'string' },
            due: { type: 'string' },
          },
        },
      },
      close_ids: { type: 'array', items: { type: 'string' } },
    },
  };

  const res = UrlFetchApp.fetch('https://api.anthropic.com/v1/messages', {
    method: 'post',
    contentType: 'application/json',
    muteHttpExceptions: true,
    headers: {
      'x-api-key': apiKey,
      'anthropic-version': '2026-10-21',
      'anthropic-beta': 'server-side-fallback-2026-07-01',
    },
    payload: JSON.stringify({
      model: MODEL,
      max_tokens: 16000,
      fallbacks: 'default',
      output_config: { effort: 'low', format: { type: 'json_schema', schema: schema } },
      system: system,
      messages: [{ role: 'user', content: user }],
    }),
  });

  const code = res.getResponseCode();
  if (code !== 200) throw new Error('Claude API ' + code + ': ' + res.getContentText().slice(0, 500));
  const data = JSON.parse(res.getContentText());
  if (data.stop_reason === 'refusal') return { add: [], close_ids: [] };
  if (data.stop_reason === 'max_tokens') throw new Error('Claude response was cut off');
  const textBlock = (data.content || []).filter(b => b.type === 'text').pop();
  if (!textBlock) throw new Error('No text in Claude response');
  return JSON.parse(textBlock.text);
}

function applyResult_(result, sourceText) {
  const sh = sheet_(ITEMS_SHEET, ITEM_HEADERS);
  (result.close_ids || []).forEach(id => setStatusInternal_(sh, id, 'done'));
  (result.add || []).forEach(it => {
    sh.appendRow([
      Utilities.getUuid().slice(0, 8),
      it.type,
      it.title,
      it.details || '',
      "'" + (it.due || ''), // leading quote keeps Sheets from converting to a date
      'open',
      new Date(),
      sourceText.slice(0, 300),
    ]);
  });
}

function setStatusInternal_(sh, id, status) {
  const last = sh.getLastRow();
  if (last < 2) return;
  const ids = sh.getRange(2, 1, last - 1, 1).getValues();
  for (let i = 0; i < ids.length; i++) {
    if (String(ids[i][0]) === String(id)) sh.getRange(i + 2, 6).setValue(status);
  }
}

// ---------- Helpers ----------

function readItems_() {
  const rows = sheet_(ITEMS_SHEET, ITEM_HEADERS).getDataRange().getValues().slice(1);
  return rows.filter(r => r[0] !== '').map(r => ({
    id: String(r[0]),
    type: String(r[1]),
    title: String(r[2]),
    details: String(r[3]),
    due: String(r[4]),
    status: String(r[5]),
    created: r[6] instanceof Date ? r[6].toISOString() : String(r[6]),
    source: String(r[7]),
  }));
}

function sheet_(name, headers) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    sh.appendRow(headers);
    sh.setFrozenRows(1);
  }
  return sh;
}

function checkKey_(key) {
  const secret = PropertiesService.getScriptProperties().getProperty('SECRET');
  return !!secret && key === secret;
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

/** Run once from the editor to confirm everything works without your phone. */
function testWithSampleMessage() {
  sheet_(MESSAGES_SHEET, MESSAGE_HEADERS).appendRow([
    new Date(), 'Can you pick up milk and dog food on the way home? Also dinner at my parents Saturday at 6', false,
  ]);
  processPending_();
  console.log(JSON.stringify(readItems_(), null, 2));
}
