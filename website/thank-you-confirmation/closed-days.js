/* On a weekend or a day the offices are closed, the thank-you page says so and names the next working day.
   The list is written by website/scripts/closed-days.py from the portal's calendar. Never edit it by hand. */
(function (root) {
  var CLOSED = '2026-01-01 2026-01-19 2026-04-02 2026-04-03 2026-04-08 2026-04-09 2026-05-22 2026-05-23 2026-05-25 2026-07-03 2026-09-07 2026-09-12 2026-09-13 2026-09-21 2026-09-26 2026-09-27 2026-10-03 2026-10-04 2026-11-26 2026-12-25 2027-01-01 2027-01-18 2027-04-22 2027-04-23 2027-04-28 2027-04-29 2027-05-31 2027-06-11 2027-06-12 2027-07-05 2027-09-06 2027-10-02 2027-10-03 2027-10-11 2027-10-16 2027-10-17 2027-10-23 2027-10-24 2027-11-25 2027-12-24 2027-12-31 2028-01-17 2028-04-11 2028-04-12 2028-04-17 2028-04-18 2028-05-29 2028-05-31 2028-06-01 2028-07-04 2028-09-04 2028-09-21 2028-09-22 2028-09-30 2028-10-05 2028-10-06 2028-10-12 2028-10-13 2028-11-23 2028-12-25 2029-01-01 2029-01-15 2029-03-31 2029-04-01 2029-04-06 2029-04-07 2029-05-20 2029-05-21 2029-05-28 2029-07-04 2029-09-03 2029-09-10 2029-09-11 2029-09-19 2029-09-24 2029-09-25 2029-10-01 2029-10-02 2029-11-22 2029-12-25 2030-01-01 2030-01-21 2030-04-18 2030-04-19 2030-04-24 2030-04-25 2030-05-27 2030-06-07 2030-06-08 2030-07-04 2030-09-02 2030-09-28 2030-09-29 2030-10-07 2030-10-12 2030-10-13 2030-10-19 2030-10-20 2030-11-28 2030-12-25 2031-01-01 2031-01-20 2031-04-08 2031-04-09 2031-04-14 2031-04-15 2031-05-26 2031-05-28 2031-05-29 2031-07-04 2031-09-01 2031-09-18 2031-09-19 2031-09-27 2031-10-02 2031-10-03 2031-10-09 2031-10-10 2031-11-27 2031-12-25'; /* closed-days sha256: 7761edeebaaa6c2bf80e73c17b82f2bc10bdd5284baebceede1438f8d83a32e2 */
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  var LAST_YEAR = CLOSED.slice(-10, -6);

  function isClosed(day) {
    var weekday = day.getUTCDay();
    return weekday === 0 || weekday === 6 || CLOSED.indexOf(day.toISOString().slice(0, 10)) !== -1;
  }

  /* Ohio's date, wherever the visitor is; empty text on a working day or when the list has run out. */
  function closedNote(now) {
    var parts = {};
    new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: 'numeric', day: 'numeric' })
      .formatToParts(now).forEach(function (part) { parts[part.type] = Number(part.value); });
    var day = new Date(Date.UTC(parts.year, parts.month - 1, parts.day));
    if (!isClosed(day)) return '';
    while (isClosed(day)) day.setUTCDate(day.getUTCDate() + 1);
    if (day.getUTCFullYear() > Number(LAST_YEAR)) return '';
    return 'Our offices are closed today. We\'ll start calling families back on ' + DAYS[day.getUTCDay()] + ', ' + MONTHS[day.getUTCMonth()] + ' ' + day.getUTCDate() + '.';
  }

  if (typeof module !== 'undefined') { module.exports = closedNote; return; }
  var note = closedNote(new Date());
  var line = root.document.getElementById('when-we-call');
  if (note && line) line.textContent = note;
})(this);
