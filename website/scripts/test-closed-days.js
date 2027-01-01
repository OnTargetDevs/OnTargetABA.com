// node website/scripts/test-closed-days.js : the closed-day line on the thank-you page
const assert = require('assert');
const note = require('../thank-you-confirmation/closed-days.js');
const at = (text) => note(new Date(text));
const says = (day) => `Our offices are closed today. We'll start calling families back on ${day}.`;

assert.strictEqual(at('2026-12-24T15:00:00-05:00'), '', 'working day');
assert.strictEqual(at('2026-12-25T10:24:00-05:00'), says('Monday, December 28'), 'closed Friday, then the weekend');
assert.strictEqual(at('2026-12-26T12:00:00-05:00'), says('Monday, December 28'), 'Saturday');
assert.strictEqual(at('2026-12-27T23:59:00-05:00'), says('Monday, December 28'), 'Sunday night');
assert.strictEqual(at('2026-12-28T00:01:00-05:00'), '', 'Monday');
assert.strictEqual(at('2027-01-01T09:00:00-05:00'), says('Monday, January 4'), 'New Year');
// Thursday 10:30 PM in Utah is already the closed Friday in Ohio; Sunday 10:30 PM there is Monday here.
assert.strictEqual(at('2026-12-24T22:30:00-07:00'), says('Monday, December 28'), 'Utah evening before a closed day');
assert.strictEqual(at('2026-12-27T22:30:00-07:00'), '', 'Utah Sunday evening');
// Martin Luther King Day is a work day.
assert.strictEqual(at('2027-01-18T12:00:00-05:00'), '', 'open on MLK Day');
// Passover 2027: closed Thursday and Friday, April 22 and 23, then the weekend.
assert.strictEqual(at('2027-04-22T12:00:00-04:00'), says('Monday, April 26'), 'two closed days before a weekend');
assert.strictEqual(at('2027-09-04T12:00:00-04:00'), says('Tuesday, September 7'), 'weekend before Labor Day');
assert.strictEqual(at('2032-01-03T12:00:00-05:00'), '', 'after the list ends');
console.log('closed-day line: ok');
