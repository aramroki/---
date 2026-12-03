// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Один цикл опроса FIRMS → погода → подписки → оповещения.

import { fetchClusters, type FireCluster } from './firms';
import { note, t } from './i18n';
import { evaluate } from './risk';
import { estimateTimeRange } from './spread';
import { sendMessage } from './telegram';
import type { Env, Language, Subscription } from './types';
import { getWeather, type WeatherSnapshot } from './weather';

interface AlertRow {
  id: number;
  chat_id: number;
  name: string;
  lat: number;
  lon: number;
  radius_km: number;
}

const DIRECTIONS = ['dir_n', 'dir_ne', 'dir_e', 'dir_se', 'dir_s', 'dir_sw', 'dir_w', 'dir_nw'];

function directionKey(bearing: number): string {
  return DIRECTIONS[Math.round(bearing / 45) % 8];
}

function allSubscriptions(env: Env): Promise<AlertRow[]> {
  return env.DB.prepare(
    'SELECT id, chat_id, name, lat, lon, radius_km FROM subscriptions ORDER BY id',
  ).all<AlertRow>().then((result) => result.results);
}

async function languageOf(env: Env, chatId: number): Promise<Language> {
  const row = (await env.DB.prepare('SELECT language FROM users WHERE chat_id = ?')
    .bind(chatId)
    .first()) as { language: string } | null;
  return row?.language === 'kk' ? 'kk' : 'ru';
}

async function alreadySent(env: Env, chatId: number, clusterId: string): Promise<boolean> {
  const hours = Number(env.DEDUPE_HOURS ?? '6');
  const row = await env.DB.prepare(
    `SELECT 1 FROM alerts
     WHERE chat_id = ? AND cluster_id = ? AND sent_at >= datetime('now', ?)`,
  )
    .bind(chatId, clusterId, `-${hours} hours`)
    .first();
  return Boolean(row);
}

function alertText(
  language: Language,
  cluster: FireCluster,
  subscription: AlertRow,
  weather: WeatherSnapshot,
  decision: { distanceKm: number; bearing: number },
): string {
  const eta = estimateTimeRange(
    decision.distanceKm,
    weather.windSpeedKmh,
    weather.humidityPct,
    'steppe',
  );
  const lines = [
    t(language, 'alert_title', { place: subscription.name }),
    t(language, 'alert_coords', {
      lat: cluster.lat.toFixed(4),
      lon: cluster.lon.toFixed(4),
    }),
    t(language, 'alert_distance', {
      distance: decision.distanceKm.toFixed(1),
      side: t(language, directionKey(decision.bearing)),
      bearing: Math.round(decision.bearing),
    }),
    t(language, 'alert_weather', {
      wind: Math.round(weather.windSpeedKmh),
      humidity: Math.round(weather.humidityPct),
    }),
    t(language, 'alert_time', { time: cluster.acquiredUtc.toISOString().slice(11, 16) }),
    t(language, 'alert_eta', {
      min: Math.round(eta.minHours),
      max: Math.round(eta.maxHours),
    }),
    t(language, 'alert_radius', { radius: subscription.radius_km }),
  ];
  return note(language, lines.join('\n'));
}

export async function runPoll(env: Env): Promise<number> {
  if (!env.FIRMS_MAP_KEY || env.FIRMS_MAP_KEY.includes('PLACEHOLDER')) return 0;
  const clusters = await fetchClusters(env);
  if (!clusters.length) return 0;
  // Сохраняем свежие кластеры для карты Mini App (живые очаги).
  for (const cluster of clusters.slice(0, 100)) {
    await env.DB.prepare(
      `INSERT OR REPLACE INTO fire_clusters
       (cluster_id, lat, lon, max_frp, size, acquired_at, updated_at)
       VALUES (?, ?, ?, ?, ?, ?, datetime('now'))`,
    )
      .bind(
        cluster.id,
        cluster.lat,
        cluster.lon,
        cluster.maxFrp,
        cluster.points.length,
        cluster.acquiredUtc.toISOString(),
      )
      .run();
  }

  const subscriptions = await allSubscriptions(env);
  if (!subscriptions.length) return 0;

  const weatherByCluster = new Map<string, WeatherSnapshot>();
  for (const cluster of clusters.slice(0, 30)) {
    const weather = await getWeather(env, cluster.lat, cluster.lon, cluster.acquiredUtc);
    if (weather) weatherByCluster.set(cluster.id, weather);
  }

  let sent = 0;
  for (const cluster of clusters) {
    const weather = weatherByCluster.get(cluster.id);
    if (!weather) continue;
    for (const subscription of subscriptions) {
      const decision = await evaluate(env, cluster, weather, subscription as Subscription);
      if (!decision.shouldAlert) continue;
      if (await alreadySent(env, subscription.chat_id, cluster.id)) continue;
      const language = await languageOf(env, subscription.chat_id);
      await sendMessage(
        env,
        subscription.chat_id,
        alertText(language, cluster, subscription, weather, decision),
        undefined,
        { disable_web_page_preview: true },
      );
      await env.DB.prepare(
        'INSERT INTO alerts (chat_id, cluster_id, place_name) VALUES (?, ?, ?)',
      )
        .bind(subscription.chat_id, cluster.id, subscription.name)
        .run();
      sent += 1;
    }
  }
  return sent;
}
