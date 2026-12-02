// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Работа с D1: пользователи, подписки, история alerts.

import type { Env, Language, Subscription } from './types';

interface UserRow {
  chat_id: number;
  language: string;
}

interface SubscriptionRow {
  id: number;
  name: string;
  lat: number;
  lon: number;
  radius_km: number;
}

export async function ensureUser(env: Env, chatId: number, language: Language): Promise<void> {
  await env.DB.prepare(
    'INSERT INTO users (chat_id, language) VALUES (?, ?) ON CONFLICT(chat_id) DO NOTHING',
  )
    .bind(chatId, language)
    .run();
}

export async function getLanguage(env: Env, chatId: number): Promise<Language> {
  const row = (await env.DB.prepare('SELECT language FROM users WHERE chat_id = ?')
    .bind(chatId)
    .first()) as UserRow | null;
  return row?.language === 'kk' ? 'kk' : 'ru';
}

export async function setLanguage(env: Env, chatId: number, language: Language): Promise<void> {
  await ensureUser(env, chatId, language);
  await env.DB.prepare('UPDATE users SET language = ? WHERE chat_id = ?')
    .bind(language, chatId)
    .run();
}

export async function listSubscriptions(env: Env, chatId: number): Promise<Subscription[]> {
  const result = await env.DB.prepare(
    'SELECT id, name, lat, lon, radius_km FROM subscriptions WHERE chat_id = ? ORDER BY id',
  )
    .bind(chatId)
    .all<SubscriptionRow>();
  return result.results;
}

export async function deleteUser(env: Env, chatId: number): Promise<void> {
  await env.DB.prepare('DELETE FROM alerts WHERE chat_id = ?').bind(chatId).run();
  await env.DB.prepare('DELETE FROM subscriptions WHERE chat_id = ?').bind(chatId).run();
  await env.DB.prepare('DELETE FROM users WHERE chat_id = ?').bind(chatId).run();
}
