// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { parseCommand } from '../src/commands';

test('команда парсится со слешем и без', () => {
  assert.deepEqual(parseCommand('/start'), { command: 'start', args: [] });
  assert.deepEqual(parseCommand('start'), { command: 'start', args: [] });
});

test('упоминание бота не мешает', () => {
  assert.deepEqual(parseCommand('/map@Stepsignalamirandartyom_bot'), {
    command: 'map',
    args: [],
  });
});

test('аргументы сохраняются', () => {
  assert.deepEqual(parseCommand('/lang kk'), { command: 'lang', args: ['kk'] });
});
