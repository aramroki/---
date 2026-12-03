// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { MINIAPP_HTML } from '../src/miniapp_html';

test('встроенный JavaScript Mini App синтаксически корректен', () => {
  const scripts = [...MINIAPP_HTML.matchAll(/<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/g)];
  assert.ok(scripts.length > 0);
  for (const script of scripts) {
    assert.doesNotThrow(() => new Function(script[1]));
  }
});
