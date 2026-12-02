// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Минимальный клиент Telegram Bot API для Worker.

import type { Env } from './types';

const API_BASE = 'https://api.telegram.org/bot';

export async function callTelegram(
  token: string,
  method: string,
  body: Record<string, unknown>,
): Promise<Record<string, unknown>> {
  const response = await fetch(`${API_BASE}${token}/${method}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error(`Telegram ${method}: HTTP ${response.status}`);
  }
  const payload = (await response.json()) as { ok?: boolean; result?: Record<string, unknown> };
  if (!payload.ok || !payload.result) {
    throw new Error(`Telegram ${method}: bad response`);
  }
  return payload.result;
}

export async function sendMessage(
  env: Env,
  chatId: number,
  text: string,
  replyMarkup?: Record<string, unknown>,
  extra: Record<string, unknown> = {},
): Promise<void> {
  await callTelegram(env.BOT_TOKEN, 'sendMessage', {
    chat_id: chatId,
    text,
    ...(replyMarkup ? { reply_markup: replyMarkup } : {}),
    ...extra,
  });
}

export function commandMenu(): Record<string, unknown> {
  return {
    keyboard: [
      [{ text: '/search' }, { text: '/map' }],
      [{ text: '/my' }, { text: '/coords' }],
      [{ text: '/lang' }, { text: '/help' }],
    ],
    resize_keyboard: true,
    is_persistent: true,
  };
}
