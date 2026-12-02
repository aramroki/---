// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Работа с D1: пользователи, подписки, история alerts.

import type { Env, Language, Place, Subscription, UserState } from './types';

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

export async function getState(env: Env, chatId: number): Promise<UserState | null> {
  const row = (await env.DB.prepare('SELECT state, data FROM user_state WHERE chat_id = ?')
    .bind(chatId)
    .first()) as { state: string; data: string } | null;
  if (!row) return null;
  try {
    return { state: row.state, data: JSON.parse(row.data) as Record<string, unknown> };
  } catch {
    return { state: row.state, data: {} };
  }
}

export async function setState(
  env: Env,
  chatId: number,
  state: string,
  data: Record<string, unknown> = {},
): Promise<void> {
  await env.DB.prepare(
    `INSERT INTO user_state (chat_id, state, data, updated_at)
     VALUES (?, ?, ?, datetime('now'))
     ON CONFLICT(chat_id) DO UPDATE SET
       state = excluded.state, data = excluded.data, updated_at = datetime('now')`,
  )
    .bind(chatId, state, JSON.stringify(data))
    .run();
}

export async function clearState(env: Env, chatId: number): Promise<void> {
  await env.DB.prepare('DELETE FROM user_state WHERE chat_id = ?').bind(chatId).run();
}

export async function addSubscription(
  env: Env,
  chatId: number,
  place: Place,
  radiusKm: number,
): Promise<void> {
  await env.DB.prepare(
    `INSERT INTO subscriptions (chat_id, place_id, name, lat, lon, radius_km)
     VALUES (?, ?, ?, ?, ?, ?)`,
  )
    .bind(chatId, String(place.id), place.name, place.lat, place.lon, radiusKm)
    .run();
}

export async function deleteSubscription(
  env: Env,
  chatId: number,
  subscriptionId: number,
): Promise<boolean> {
  const result = await env.DB.prepare(
    'DELETE FROM subscriptions WHERE chat_id = ? AND id = ?',
  )
    .bind(chatId, subscriptionId)
    .run();
  return (result.meta?.changes ?? 0) > 0;
}

export async function deleteUser(env: Env, chatId: number): Promise<void> {
  await env.DB.prepare('DELETE FROM user_state WHERE chat_id = ?').bind(chatId).run();
  await env.DB.prepare('DELETE FROM alerts WHERE chat_id = ?').bind(chatId).run();
  await env.DB.prepare('DELETE FROM subscriptions WHERE chat_id = ?').bind(chatId).run();
  await env.DB.prepare('DELETE FROM users WHERE chat_id = ?').bind(chatId).run();
}
