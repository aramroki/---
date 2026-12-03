// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Cloudflare Worker: Telegram webhook, поиск мест и подписки в D1.

import { parseCommand } from './commands';
import {
  addSubscription,
  clearState,
  deleteSubscription,
  deleteUser,
  ensureUser,
  getLanguage,
  getState,
  listSubscriptions,
  setLanguage,
  setState,
} from './db';
import { langFromTelegram, note, t } from './i18n';
import { placeKeyboard, radiusKeyboard, subscriptionsKeyboard } from './keyboards';
import { MINIAPP_HTML } from './miniapp_html';
import { runPoll } from './poll';
import { runBacktest } from './stats';
import { nearestPlaces, parseCoordinates, parseRadius, searchPlaces } from './places';
import { callTelegram, commandMenu, sendMessage } from './telegram';
import type { Env, Language, MessageUpdate, Place } from './types';
import { validateInitData } from './webapp';

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

async function apiUser(request: Request, env: Env): Promise<{ id: number; language_code?: string }> {
  const initData = request.headers.get('X-Telegram-Init-Data') || '';
  try {
    return await validateInitData(initData, env.BOT_TOKEN);
  } catch (error) {
    const message = error instanceof Error ? error.message : 'invalid initData';
    console.warn(`initData: ${message}, length=${initData.length}`);
    throw error;
  }
}

async function answer(env: Env, chatId: number, language: Language, text: string): Promise<void> {
  await sendMessage(env, chatId, note(language, text));
}

async function languageOf(env: Env, chatId: number, fromLanguage?: string): Promise<Language> {
  await ensureUser(env, chatId, langFromTelegram(fromLanguage));
  return getLanguage(env, chatId);
}

function asPlace(value: unknown): Place | null {
  if (!value || typeof value !== 'object') return null;
  const place = value as Partial<Place>;
  if (
    typeof place.id !== 'number' ||
    typeof place.name !== 'string' ||
    typeof place.lat !== 'number' ||
    typeof place.lon !== 'number'
  ) {
    return null;
  }
  return {
    id: place.id,
    name: place.name,
    name_ru: place.name_ru ?? null,
    name_kk: place.name_kk ?? null,
    lat: place.lat,
    lon: place.lon,
    region: place.region ?? null,
    district: place.district ?? null,
    place: place.place ?? 'village',
  };
}

interface SummaryRow {
  place: string;
  candidates: number;
  alerts: number;
  suppressed_night: number;
  suppressed_wind: number;
  false_alarms: number | null;
  misses: number | null;
  median_delay_h: number | null;
}

async function showStats(env: Env, chatId: number, language: Language): Promise<void> {
  const rows = (await env.DB.prepare(
    `SELECT place, candidates, alerts, suppressed_night, suppressed_wind,
            false_alarms, misses, median_delay_h FROM backtest_summary ORDER BY place`,
  ).all<SummaryRow>()).results;

  const lines: string[] = [];
  if (rows.length) {
    lines.push(t(language, 'stats_title'));
    for (const row of rows) {
      lines.push(
        t(language, 'stats_line', {
          place: row.place,
          c: row.candidates,
          a: row.alerts,
          n: row.suppressed_night,
          w: row.suppressed_wind,
          f: row.false_alarms === null ? '—' : row.false_alarms,
          m: row.misses === null ? '—' : row.misses,
          d: row.median_delay_h === null ? '—' : row.median_delay_h.toFixed(2),
        }),
      );
    }
    lines.push(t(language, 'stats_note'));
  } else {
    lines.push(t(language, 'stats_no_data'));
  }

  const today = (await env.DB.prepare(
    "SELECT COUNT(*) AS n FROM alerts WHERE date(sent_at) = date('now')",
  ).first()) as { n: number } | null;
  const total = (await env.DB.prepare('SELECT COUNT(*) AS n FROM alerts').first()) as
    | { n: number }
    | null;
  const places = (await env.DB.prepare(
    'SELECT place_name, COUNT(*) AS n FROM alerts GROUP BY place_name ORDER BY n DESC LIMIT 5',
  ).all<{ place_name: string; n: number }>()).results;

  lines.push(t(language, 'stats_live'));
  lines.push(
    t(language, 'stats_live_line', {
      today: today?.n ?? 0,
      total: total?.n ?? 0,
      places: places.length
        ? places.map((item) => `${item.place_name}: ${item.n}`).join(', ')
        : '—',
    }),
  );
  await answer(env, chatId, language, lines.join('\n'));
}

async function showMy(env: Env, chatId: number, language: Language): Promise<void> {
  const items = await listSubscriptions(env, chatId);
  if (!items.length) {
    await answer(env, chatId, language, t(language, 'my_empty'));
    return;
  }
  const lines = [t(language, 'my_title', { count: items.length })];
  items.forEach((item, index) => {
    lines.push(t(language, 'my_item', { index: index + 1, name: item.name, radius: item.radius_km }));
  });
  await sendMessage(
    env,
    chatId,
    note(language, lines.join('\n')),
    subscriptionsKeyboard(items, language),
  );
}

async function saveSubscription(env: Env, chatId: number, language: Language, radius: number): Promise<void> {
  const state = await getState(env, chatId);
  const place = asPlace(state?.data.selected);
  if (!place) return;
  const limit = Number(env.MAX_SUBSCRIPTIONS ?? '5');
  const current = await listSubscriptions(env, chatId);
  if (current.length >= limit) {
    await clearState(env, chatId);
    await answer(env, chatId, language, t(language, 'limit_reached'));
    return;
  }
  await addSubscription(env, chatId, place, radius);
  await clearState(env, chatId);
  await answer(env, chatId, language, t(language, 'subscribed', { name: place.name, radius }));
}

async function handleCommand(
  env: Env,
  chatId: number,
  fromLanguage: string | undefined,
  rawText: string,
): Promise<void> {
  const { command, args } = parseCommand(rawText);
  const language = await languageOf(env, chatId, fromLanguage);

  switch (command) {
    case 'start':
      await sendMessage(env, chatId, note(language, t(language, 'start')), commandMenu());
      break;
    case 'help':
      await answer(env, chatId, language, t(language, 'help'));
      break;
    case 'about':
      await answer(env, chatId, language, t(language, 'about'));
      break;
    case 'stats':
      await showStats(env, chatId, language);
      break;
    case 'backtest':
      const admins = (env.ADMIN_CHAT_ID ?? '').split(',').filter(Boolean);
      if (admins.includes(String(chatId))) {
        const count = await runBacktest(env);
        await answer(env, chatId, language, `Backtest: ${count}`);
      }
      break;
    case 'my':
      await showMy(env, chatId, language);
      break;
    case 'stop':
      await deleteUser(env, chatId);
      await answer(env, chatId, language, t(language, 'stopped'));
      break;
    case 'lang': {
      const requested = (args[0] || '').toLowerCase();
      if (requested === 'ru' || requested === 'kk') {
        await setLanguage(env, chatId, requested);
        await answer(env, chatId, requested, t(requested, 'language_saved'));
        break;
      }
      await sendMessage(env, chatId, note(language, 'RU / Қазақша'), {
        inline_keyboard: [
          [
            { text: 'Русский', callback_data: 'lang:ru' },
            { text: 'Қазақша', callback_data: 'lang:kk' },
          ],
        ],
      });
      break;
    }
    case 'map': {
      const url = env.MINIAPP_URL;
      if (!url) {
        await answer(env, chatId, language, 'Mini App пока не настроен');
        break;
      }
      await sendMessage(
        env,
        chatId,
        note(language, t(language, 'map_link')),
        {
          inline_keyboard: [
            [{ text: t(language, 'map_button'), web_app: { url } }],
          ],
        },
        { disable_web_page_preview: true },
      );
      break;
    }
    case 'search':
      await setState(env, chatId, 'waiting_search');
      await answer(env, chatId, language, t(language, 'search_prompt'));
      break;
    case 'coords':
    case 'location':
      await setState(env, chatId, 'waiting_coords');
      await answer(env, chatId, language, t(language, 'coords_prompt'));
      break;
    default:
      await answer(env, chatId, language, t(language, 'unknown'));
  }
}

async function handlePlaces(
  env: Env,
  chatId: number,
  language: Language,
  places: Place[],
  extra: Record<string, unknown> = {},
): Promise<void> {
  if (!places.length) {
    await answer(env, chatId, language, t(language, 'search_no_results'));
    return;
  }
  await setState(env, chatId, 'waiting_place', {
    candidates: places,
    ...extra,
  });
  const caption = extra.exact
    ? t(language, 'place_choose')
    : t(language, 'search_choose', { count: places.length });
  await sendMessage(env, chatId, note(language, caption), placeKeyboard(places, language, Boolean(extra.exact)));
}

async function handleTextState(
  env: Env,
  chatId: number,
  language: Language,
  text: string,
): Promise<void> {
  const state = await getState(env, chatId);
  if (!state) {
    await answer(env, chatId, language, t(language, 'unknown'));
    return;
  }
  if (state.state === 'waiting_search') {
    const places = await searchPlaces(env, text);
    await handlePlaces(env, chatId, language, places);
    return;
  }
  if (state.state === 'waiting_coords') {
    const parsed = parseCoordinates(text);
    if (!parsed) {
      await answer(env, chatId, language, t(language, 'coords_invalid'));
      return;
    }
    const places = await nearestPlaces(env, parsed.lat, parsed.lon);
    await handlePlaces(env, chatId, language, places, {
      exact: { lat: parsed.lat, lon: parsed.lon },
    });
    return;
  }
  if (state.state === 'waiting_custom_radius') {
    const radius = parseRadius(text);
    if (radius === null) {
      await answer(env, chatId, language, t(language, 'radius_invalid'));
      return;
    }
    await saveSubscription(env, chatId, language, radius);
    return;
  }
  await answer(env, chatId, language, t(language, 'unknown'));
}

async function handleLocation(
  env: Env,
  chatId: number,
  language: Language,
  lat: number,
  lon: number,
): Promise<void> {
  const places = await nearestPlaces(env, lat, lon);
  await handlePlaces(env, chatId, language, places, { exact: { lat, lon } });
}

async function handleCallback(env: Env, update: MessageUpdate): Promise<void> {
  const query = update.callback_query;
  if (!query) return;
  await callTelegram(env.BOT_TOKEN, 'answerCallbackQuery', { callback_query_id: query.id });
  const chatId = query.message?.chat.id ?? query.from.id;
  const language = await languageOf(env, chatId, query.from.language_code);
  const data = query.data || '';
  const state = await getState(env, chatId);

  if (data.startsWith('lang:')) {
    const next = data.split(':')[1] === 'kk' ? 'kk' : 'ru';
    await setLanguage(env, chatId, next);
    await answer(env, chatId, next, t(next, 'language_saved'));
    return;
  }
  if (data.startsWith('place:') || data.startsWith('exact:')) {
    const candidates = (state?.data.candidates as Place[] | undefined) ?? [];
    const place =
      data.startsWith('exact:')
        ? {
            id: 0,
            name: t(language, 'exact_point'),
            name_ru: null,
            name_kk: null,
            lat: Number((state?.data.exact as { lat?: number } | undefined)?.lat ?? 0),
            lon: Number((state?.data.exact as { lon?: number } | undefined)?.lon ?? 0),
            region: null,
            district: null,
            place: 'point',
          }
        : candidates[Number(data.split(':')[1])];
    if (!place) return;
    await setState(env, chatId, 'waiting_radius', { selected: place });
    const radius = Number(env.DEFAULT_RADIUS_KM ?? '25');
    await sendMessage(
      env,
      chatId,
      note(language, t(language, 'radius_prompt', { name: place.name, default: radius })),
      radiusKeyboard(language),
    );
    return;
  }
  if (data.startsWith('radius:')) {
    const value = data.split(':')[1];
    if (value === 'custom') {
      await setState(env, chatId, 'waiting_custom_radius', state?.data ?? {});
      await answer(env, chatId, language, t(language, 'radius_custom_prompt'));
      return;
    }
    const radius = parseRadius(value);
    if (radius === null) return;
    await saveSubscription(env, chatId, language, radius);
    return;
  }
  if (data.startsWith('subdel:')) {
    await deleteSubscription(env, chatId, Number(data.split(':')[1]));
    await answer(env, chatId, language, t(language, 'sub_deleted'));
    await showMy(env, chatId, language);
  }
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === '/health') return json({ ok: true });

    if (url.pathname === '/') {
      return new Response(MINIAPP_HTML, {
        headers: { 'Content-Type': 'text/html; charset=utf-8' },
      });
    }

    if (url.pathname === '/api/subscriptions' && request.method === 'GET') {
      try {
        const user = await apiUser(request, env);
        const rows = (await env.DB.prepare(
          'SELECT id, name, lat, lon, radius_km FROM subscriptions WHERE chat_id = ? ORDER BY id',
        )
          .bind(user.id)
          .all<{ id: number; name: string; lat: number; lon: number; radius_km: number }>()).results;
        return json({
          language: user.language_code === 'kk' ? 'kk' : 'ru',
          subscriptions: rows,
        });
      } catch (error) {
        return json(
          { error: error instanceof Error ? error.message : 'unauthorized' },
          401,
        );
      }
    }

    if (url.pathname === '/api/fires' && request.method === 'GET') {
      try {
        await apiUser(request, env);
        const fires = (await env.DB.prepare(
          `SELECT cluster_id, lat, lon, max_frp, size, acquired_at
           FROM fire_clusters
           WHERE acquired_at >= datetime('now', '-1 day')
           ORDER BY acquired_at DESC LIMIT 100`,
        ).all()).results;
        return json({ fires });
      } catch (error) {
        return json(
          { error: error instanceof Error ? error.message : 'unauthorized' },
          401,
        );
      }
    }

    const deleteMatch = url.pathname.match(/^\/api\/subscriptions\/(\d+)\/delete$/);
    if (deleteMatch && request.method === 'POST') {
      try {
        const user = await apiUser(request, env);
        const ok = await deleteSubscription(env, user.id, Number(deleteMatch[1]));
        return json({ ok });
      } catch (error) {
        return json(
          { error: error instanceof Error ? error.message : 'unauthorized' },
          401,
        );
      }
    }

    const expectedPath = `/webhook/${env.WEBHOOK_SECRET}`;
    if (url.pathname !== expectedPath || request.method !== 'POST') {
      return new Response('StepSignal Worker', { status: 200 });
    }
    if (!env.BOT_TOKEN || !env.WEBHOOK_SECRET) return json({ error: 'missing secrets' }, 500);

    const update = (await request.json()) as MessageUpdate;
    const message = update.message;
    if (message?.text) {
      const chatId = message.chat.id;
      if (message.text.trim().startsWith('/')) {
        await handleCommand(env, chatId, message.from?.language_code, message.text);
      } else {
        const language = await languageOf(env, chatId, message.from?.language_code);
        await handleTextState(env, chatId, language, message.text);
      }
    } else if (message?.location) {
      const chatId = message.chat.id;
      const language = await languageOf(env, chatId, message.from?.language_code);
      await handleLocation(env, chatId, language, message.location.latitude, message.location.longitude);
    } else if (update.callback_query) {
      await handleCallback(env, update);
    }
    return json({ ok: true });
  },

  async scheduled(
    _controller: ScheduledController,
    env: Env,
    ctx: ExecutionContext,
  ): Promise<void> {
    ctx.waitUntil(runPoll(env));
  },
};
