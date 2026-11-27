import test from 'node:test';
import assert from 'node:assert/strict';
import {formatSourceDate,calendarDate} from '../dist/dates.js';
test('publication dates preserve source day across timezone offsets',()=>{
  assert.equal(formatSourceDate('2026-11-15T23:45:00-08:00'),'15 Nov 2026');
  assert.equal(formatSourceDate('2026-11-15T00:15:00+14:00'),'15 Nov 2026');
});
test('invalid dates do not become plausible dates',()=>{
  assert.equal(calendarDate('2026-02-30'),null);
  assert.equal(calendarDate('3 days ago'),null);
});
