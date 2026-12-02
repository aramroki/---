// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Проверка initData Telegram WebApp через Web Crypto.
// Перебирает известные варианты вычисления (разные версии Bot API).

export interface WebAppUser {
  id: number;
  language_code?: string;
  first_name?: string;
}

const MAX_AGE_SECONDS = 86400;

function toHex(buffer: ArrayBuffer): string {
  return [...new Uint8Array(buffer)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
}

async function hmac(key: ArrayBuffer | string, message: string): Promise<ArrayBuffer> {
  const keyData =
    typeof key === 'string' ? new TextEncoder().encode(key) : key;
  const cryptoKey = await crypto.subtle.importKey(
    'raw',
    keyData,
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  );
  return crypto.subtle.sign('HMAC', cryptoKey, new TextEncoder().encode(message));
}

function checkString(entries: [string, string][]): string {
  return entries
    .sort(([left], [right]) => (left < right ? -1 : left > right ? 1 : 0))
    .map(([key, value]) => `${key}=${value}`)
    .join('\n');
}

export async function validateInitData(
  initData: string,
  botToken: string,
): Promise<WebAppUser> {
  if (!initData || !botToken) throw new Error('Пустые initData или BOT_TOKEN');
  const params = new URLSearchParams(initData);
  const received = params.get('hash');
  if (!received) throw new Error('Нет hash');

  const userRaw = params.get('user') ?? '{}';
  const authDate = Number(params.get('auth_date') ?? '0');
  if (!Number.isFinite(authDate) || Math.abs(Date.now() / 1000 - authDate) > MAX_AGE_SECONDS) {
    throw new Error('Устаревшие initData');
  }

  let user: WebAppUser;
  try {
    user = JSON.parse(userRaw) as WebAppUser;
  } catch {
    throw new Error('Битый user');
  }
  if (!user || typeof user.id !== 'number') throw new Error('Нет user.id');

  params.delete('hash');
  const all = [...params.entries()] as [string, string][];
  const withoutSignature = all.filter(([key]) => key !== 'signature');

  const secretWebAppData = await hmac('WebAppData', botToken);
  const secretTokenFirst = await hmac(botToken, 'WebAppData');

  const variants: { name: string; secret: ArrayBuffer; entries: [string, string][] }[] = [
    { name: 'webappdata-no-signature', secret: secretWebAppData, entries: withoutSignature },
    { name: 'webappdata-with-signature', secret: secretWebAppData, entries: all },
    { name: 'token-no-signature', secret: secretTokenFirst, entries: withoutSignature },
    { name: 'token-with-signature', secret: secretTokenFirst, entries: all },
  ];

  const tried: string[] = [];
  for (const variant of variants) {
    const expected = toHex(await hmac(variant.secret, checkString(variant.entries)));
    tried.push(`${variant.name}:${expected.slice(0, 8)}`);
    if (expected === received) return user;
  }
  throw new Error(`Неверная подпись initData; got=${received.slice(0, 8)}; tried=${tried.join(',')}`);
}
