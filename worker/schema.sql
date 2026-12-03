-- СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
CREATE TABLE IF NOT EXISTS users (
  chat_id INTEGER PRIMARY KEY,
  language TEXT NOT NULL DEFAULT 'ru',
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS subscriptions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chat_id INTEGER NOT NULL REFERENCES users(chat_id) ON DELETE CASCADE,
  place_id TEXT,
  name TEXT NOT NULL,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  radius_km INTEGER NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_subscriptions_chat ON subscriptions(chat_id);

CREATE TABLE IF NOT EXISTS user_state (
  chat_id INTEGER PRIMARY KEY REFERENCES users(chat_id) ON DELETE CASCADE,
  state TEXT NOT NULL,
  data TEXT NOT NULL DEFAULT '{}',
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chat_id INTEGER NOT NULL REFERENCES users(chat_id) ON DELETE CASCADE,
  cluster_id TEXT NOT NULL,
  sent_at TEXT NOT NULL DEFAULT (datetime('now')),
  place_name TEXT
);
CREATE INDEX IF NOT EXISTS idx_alerts_chat_cluster ON alerts(chat_id, cluster_id);

CREATE TABLE IF NOT EXISTS weather_cache (
  cache_key TEXT PRIMARY KEY,
  payload TEXT NOT NULL,
  fetched_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS industrial_sources (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  radius_km REAL NOT NULL DEFAULT 5,
  description TEXT
);

CREATE TABLE IF NOT EXISTS fire_clusters (
  cluster_id TEXT PRIMARY KEY,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  max_frp REAL,
  size INTEGER NOT NULL,
  acquired_at TEXT NOT NULL,
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS pilot_places (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  region TEXT,
  district TEXT,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  radius_km REAL NOT NULL DEFAULT 25
);

CREATE TABLE IF NOT EXISTS archive_fires (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  acq_date TEXT NOT NULL,
  acq_time TEXT NOT NULL,
  satellite TEXT,
  frp REAL,
  hotspot_type INTEGER
);
CREATE INDEX IF NOT EXISTS idx_archive_time ON archive_fires(acq_date, acq_time);

CREATE TABLE IF NOT EXISTS ground_truth (
  cluster_id TEXT NOT NULL,
  place TEXT NOT NULL,
  actual_threat INTEGER NOT NULL,
  observed_hours REAL,
  PRIMARY KEY (cluster_id, place)
);

CREATE TABLE IF NOT EXISTS backtest_summary (
  scope TEXT NOT NULL,
  place TEXT NOT NULL,
  candidates INTEGER NOT NULL,
  alerts INTEGER NOT NULL,
  suppressed_night INTEGER NOT NULL,
  suppressed_wind INTEGER NOT NULL,
  suppressed_industrial INTEGER NOT NULL,
  suppressed_no_weather INTEGER NOT NULL,
  false_alarms INTEGER,
  misses INTEGER,
  median_delay_h REAL,
  time_error_h REAL,
  note TEXT,
  PRIMARY KEY (scope, place)
);

CREATE TABLE IF NOT EXISTS settlements (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  name_ru TEXT,
  name_kk TEXT,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  region TEXT,
  district TEXT,
  place TEXT NOT NULL,
  population INTEGER
);
CREATE INDEX IF NOT EXISTS idx_settlements_name ON settlements(name);
CREATE INDEX IF NOT EXISTS idx_settlements_coords ON settlements(lat, lon);
