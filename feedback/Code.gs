/**
 * How2Vienna feedback receiver (Google Apps Script).
 *
 * Paste this into Extensions → Apps Script of a Google Sheet, then deploy it as a
 * web app (see feedback/README.md). Every rating or message from the website is
 * added as one row in the "Feedback" tab of that Sheet.
 */

var SHEET_NAME = 'Feedback';
// Optional: put an address here to get an email for every written message (not ratings).
var NOTIFY_EMAIL = '';

var HEADERS = ['Received', 'Kind', 'Rating', 'Topic', 'Message', 'Hardest part of settling in',
               'Time in Vienna', 'Email (only with consent)', 'May contact', 'Page', 'Page title',
               'Sent from', 'Browser language', 'Status', 'Notes'];

var TOPICS = { problem: 'Got stuck / problem in Vienna', missing: 'Something missing',
               wrong: 'Wrong or out of date', idea: 'Idea', other: 'Other' };
var RATINGS = { yes: 'Yes', partly: 'Partly', no: 'No' };

function doPost(e) {
  var p = (e && e.parameter) || {};

  var kind = p.kind === 'rating' ? 'rating' : 'feedback';

  // Simple spam filters: a hidden field bots fill in, and messages sent within
  // 3 seconds of opening the page (too fast for a person to type).
  if (p.website) return reply_('ignored');
  if (kind === 'feedback' && Number(p.elapsed || 0) < 3000) return reply_('ignored');
  var message = clean_(p.message, 5000);
  var rating = RATINGS[p.rating] || '';
  if (kind === 'feedback' && !message) return reply_('empty');
  if (kind === 'rating' && !rating) return reply_('empty');

  var consent = p.contact_ok === 'yes';
  var row = [
    new Date(),
    kind === 'rating' ? 'Rating' : 'Feedback',
    rating,
    TOPICS[p.topic] || '',
    message,
    clean_(p.hardest, 3000),
    clean_(p.time_in_vienna, 50),
    consent ? clean_(p.email, 200) : '',
    kind === 'feedback' ? (consent ? 'Yes' : 'No') : '',
    clean_(p.page, 200),
    clean_(p.page_title, 200),
    clean_(p.context, 200),
    clean_(p.language, 20),
    kind === 'feedback' ? 'New' : '',
    ''
  ];

  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    sheet_().appendRow(row);
  } finally {
    lock.releaseLock();
  }

  if (NOTIFY_EMAIL && kind === 'feedback') {
    MailApp.sendEmail(NOTIFY_EMAIL, 'How2Vienna feedback: ' + (TOPICS[p.topic] || 'message'),
      message + '\n\nPage: ' + clean_(p.page_title, 200) + '\nTime in Vienna: ' + clean_(p.time_in_vienna, 50) +
      (consent && p.email ? '\nReply to: ' + clean_(p.email, 200) : ''));
  }
  return reply_('ok');
}

function doGet() {
  return ContentService.createTextOutput('How2Vienna feedback endpoint is running.');
}

// Run this once from the editor to create the tab and authorise the script.
function setup() {
  sheet_();
}

function sheet_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(SHEET_NAME);
    sh.appendRow(HEADERS);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, HEADERS.length).setFontWeight('bold');
  }
  return sh;
}

// Trim, cap the length and stop text being read as a spreadsheet formula.
function clean_(value, max) {
  var v = String(value == null ? '' : value).replace(/\u0000/g, '').trim().slice(0, max);
  if (/^[=+\-@\t\r]/.test(v)) v = "'" + v;
  return v;
}

function reply_(status) {
  return ContentService.createTextOutput(JSON.stringify({ status: status }))
    .setMimeType(ContentService.MimeType.JSON);
}
