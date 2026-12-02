// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Проверка initData Telegram WebApp через Web Crypto.

export interface WebAppUser {
  id: number;
  language_code?: string;
  first_name?: string;
}

const MAX_AGE_SECONDS = 86400;

async function telegramSecretKey(botToken: string): Promise<ArrayBuffer> {
  const webAppDataKey = await crypto.subtle.importKey(
    'raw',
    new TextEncoder().encode('WebAppData'),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  );
  return crypto.subtle.sign('HMAC', webAppDataKey, new TextEncoder().encode(botToken));
}

function toHex(buffer: ArrayBuffer): string {
  return [...new Uint8Array(buffer)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
}

export async function validateInitData(
  initData: string,
  botToken: string,
): Promise<WebAppUser> {
  if (!initData || !botToken) throw new Error('Пустые initData или BOT_TOKEN');
  const params = new URLSearchParams(initData);
  const received = params.get('hash');
  if (!received) throw new Error('Нет hash');
  params.delete('hash');
  params.delete('signature');

  const checkString = [...params.entries()]
    .sort(([left], [right]) => (left < right ? -1 : left > right ? 1 : 0))
    .map(([key, value]) => `${key}=${value}`)
    .join('\n');
  const secret = await telegramSecretKey(botToken);
  const key = await crypto.subtle.importKey('raw', secret, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const signature = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(checkString));
  const expected = toHex(signature);
  if (expected !== received) throw new Error('Неверная подпись initData');

  const authDate = Number(params.get('auth_date') ?? '0');
  if (!Number.isFinite(authDate) || Math.abs(Date.now() / 1000 - authDate) > MAX_AGE_SECONDS) {
    throw new Error('Устаревшие initData');
  }

  let user: WebAppUser;
  try {
    user = JSON.parse(params.get('user') ?? '{}') as WebAppUser;
  } catch {
    throw new Error('Битый user');
  }
  if (!user || typeof user.id !== 'number') throw new Error('Нет user.id');
  return user;
}
