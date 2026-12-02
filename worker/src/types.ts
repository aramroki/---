// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Типы Cloudflare Worker.

export interface Env {
  DB: D1Database;
  BOT_TOKEN: string;
  WEBHOOK_SECRET: string;
  MINIAPP_URL?: string;
  FIRMS_MAP_KEY?: string;
  DEFAULT_RADIUS_KM?: string;
  MAX_SUBSCRIPTIONS?: string;
  POLL_MINUTES?: string;
}

export interface TelegramUser {
  id: number;
  first_name?: string;
  language_code?: string;
}

export interface Place {
  id: number;
  name: string;
  name_ru: string | null;
  name_kk: string | null;
  lat: number;
  lon: number;
  region: string | null;
  district: string | null;
  place: string;
}

export interface UserState {
  state: string;
  data: Record<string, unknown>;
}

export interface Subscription {
  id: number;
  name: string;
  lat: number;
  lon: number;
  radius_km: number;
}

export type Language = 'ru' | 'kk';

export interface MessageUpdate {
  message?: {
    chat: { id: number };
    from?: TelegramUser;
    text?: string;
    location?: { latitude: number; longitude: number };
  };
  callback_query?: {
    id: string;
    from: TelegramUser;
    data?: string;
    message?: { chat: { id: number }; message_id: number };
  };
}
