// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { validateInitData } from '../src/webapp';

const TOKEN = 'TEST_BOT_TOKEN';

function toHex(buffer: ArrayBuffer): string {
  return [...new Uint8Array(buffer)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

async function sign(params: Record<string, string>): Promise<string> {
  const check = Object.entries(params)
    .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
    .map(([key, value]) => `${key}=${value}`)
    .join('\n');
  const webAppDataKey = await crypto.subtle.importKey(
    'raw',
    new TextEncoder().encode('WebAppData'),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  );
  const secret = await crypto.subtle.sign(
    'HMAC',
    webAppDataKey,
    new TextEncoder().encode(TOKEN),
  );
  const key = await crypto.subtle.importKey('raw', secret, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const sig = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(check));
  const query = new URLSearchParams(params);
  query.set('hash', toHex(sig));
  return query.toString();
}

function base(): Record<string, string> {
  return {
    auth_date: String(Math.floor(Date.now() / 1000)),
    user: JSON.stringify({ id: 42, language_code: 'kk' }),
  };
}

test('правильная подпись initData проходит', async () => {
  const user = await validateInitData(await sign(base()), TOKEN);
  assert.equal(user.id, 42);
  assert.equal(user.language_code, 'kk');
});

test('поле signature не ломает проверку', async () => {
  const data = await sign(base());
  const withSignature = `${data}&signature=test_ed25519_signature`;
  const user = await validateInitData(withSignature, TOKEN);
  assert.equal(user.id, 42);
});

test('битая подпись отклоняется', async () => {
  await assert.rejects(validateInitData(`${await sign(base())}&x=1`, TOKEN));
});

test('устаревшие initData отклоняются', async () => {
  const params = base();
  params.auth_date = String(Math.floor(Date.now() / 1000) - 90000);
  await assert.rejects(validateInitData(await sign(params), TOKEN));
});
