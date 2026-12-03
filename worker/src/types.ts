// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Типы Cloudflare Worker.

export interface Env {
  DB: D1Database;
  BOT_TOKEN: string;
  WEBHOOK_SECRET: string;
  ADMIN_CHAT_ID?: string;
  MINIAPP_URL?: string;
  FIRMS_MAP_KEY?: string;
  FIRMS_BUFFER_KM?: string;
  NIGHT_START_HOUR?: string;
  NIGHT_END_HOUR?: string;
  FIRMS_SOURCES?: string;
  FIRMS_DAY_RANGE?: string;
  CLUSTER_RADIUS_KM?: string;
  WEATHER_CACHE_MINUTES?: string;
  WIND_TOLERANCE_DEG?: string;
  SERIOUS_FRP_MW?: string;
  SERIOUS_WIND_KMH?: string;
  SERIOUS_DISTANCE_KM?: string;
  DEDUPE_HOURS?: string;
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
