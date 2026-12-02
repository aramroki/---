// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { langFromTelegram, note, t } from '../src/i18n';

test('язык определяется из Telegram', () => {
  assert.equal(langFromTelegram('kk'), 'kk');
  assert.equal(langFromTelegram('ru'), 'ru');
  assert.equal(langFromTelegram(undefined), 'ru');
});

test('каждое сообщение содержит пометку про 112', () => {
  for (const language of ['ru', 'kk'] as const) {
    const text = note(language, t(language, 'start'));
    assert.ok(text.includes('112'));
  }
});

test('параметры подставляются', () => {
  assert.match(t('ru', 'my_title', { count: 3 }), /3/);
});
