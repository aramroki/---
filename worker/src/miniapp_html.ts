// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Страница Mini App: карта подписок и живые очаги, тема Telegram, анимации.

export const MINIAPP_HTML = `<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>СтепьСигнал — карта подписок</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
:root { --accent:#1565c0; --bg:#f5f7fa; --card:#fff; --text:#1c2530; --hint:#667; --danger:#c62828; --fire:#ff7043; }
* { box-sizing:border-box; }
body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:var(--bg); color:var(--text); transition:background .25s,color .25s; }
header { padding:12px 16px; background:var(--accent); color:#fff; font-weight:600; position:sticky; top:0; z-index:1000; }
#map { height:50vh; min-height:300px; }
.panel { padding:12px 16px 18px; }
.actions { display:flex; gap:8px; margin-bottom:10px; }
button { border:0; border-radius:10px; padding:10px 14px; background:var(--accent); color:#fff; font-weight:600; cursor:pointer; transition:transform .15s,opacity .15s,box-shadow .15s; }
button:active { transform:scale(.97); }
button.ghost { background:transparent; color:var(--accent); border:1px solid var(--accent); }
button.danger { background:var(--danger); }
.sub { display:flex; align-items:center; gap:8px; padding:11px; margin:7px 0; background:var(--card); border-radius:12px; box-shadow:0 1px 4px #0002; animation:fadein .28s ease both; transition:transform .18s,box-shadow .18s; }
.sub:hover { transform:translateY(-1px); box-shadow:0 4px 12px #0002; }
.sub.active { outline:2px solid var(--accent); }
.sub .grow { flex:1; }
.sub small { color:var(--hint); display:block; margin-top:2px; }
.empty { padding:22px; text-align:center; color:var(--hint); }
.skeleton { height:58px; margin:7px 0; border-radius:12px; background:linear-gradient(90deg,var(--card) 25%,var(--bg) 50%,var(--card) 75%); background-size:200% 100%; animation:shimmer 1.2s linear infinite; }
@keyframes shimmer { to { background-position:-200% 0; } }
@keyframes fadein { from { opacity:0; transform:translateY(6px); } to { opacity:1; transform:none; } }
.toast { position:fixed; left:16px; right:16px; bottom:16px; padding:12px; border-radius:12px; background:var(--text); color:var(--bg); text-align:center; opacity:0; transform:translateY(12px); transition:opacity .25s,transform .25s; pointer-events:none; z-index:2000; }
.toast.show { opacity:1; transform:none; }
footer { padding:8px 16px 24px; font-size:12px; color:var(--hint); }
.legend { display:flex; gap:14px; font-size:12px; color:var(--hint); margin-top:8px; }
.dot { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:4px; }
</style>
</head>
<body>
<header>СтепьСигнал · <span id="title">Карта подписок</span></header>
<div id="map"></div>
<div class="panel">
  <div class="actions">
    <button id="fit">Все подписки</button>
    <button id="refresh" class="ghost">Обновить</button>
  </div>
  <div class="legend">
    <span><i class="dot" style="background:#c62828"></i>мои места</span>
    <span><i class="dot" style="background:#ff7043"></i>пожары за сутки</span>
  </div>
  <div id="list"><div class="skeleton"></div><div class="skeleton"></div></div>
</div>
<div class="toast" id="toast"></div>
<footer>Это не замена 112. При опасности звоните 112. © OpenStreetMap contributors</footer>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
var tg = (window.Telegram && window.Telegram.WebApp) ? window.Telegram.WebApp : null;
var initData = tg ? tg.initData : '';
if (tg) { tg.ready(); tg.expand(); }
var theme = tg && tg.themeParams ? tg.themeParams : {};
if (theme.bg_color) document.documentElement.style.setProperty('--bg', theme.bg_color);
if (theme.text_color) document.documentElement.style.setProperty('--text', theme.text_color);
if (theme.button_color) document.documentElement.style.setProperty('--accent', theme.button_color);
if (theme.hint_color) document.documentElement.style.setProperty('--hint', theme.hint_color);
if (tg && tg.colorScheme === 'dark' && !theme.card_color) {
  document.documentElement.style.setProperty('--card', '#1e1e1e');
}

var LABELS = {
  ru: { map:'Карта подписок', radius:'радиус', empty:'Подписок нет. Добавьте место через /search.', all:'Все подписки', del:'Удалить', km:'км', refresh:'Обновить', fire:'Пожар', frp:'мощность', ok:'Готово', confirm:'Удалить эту подписку?' },
  kk: { map:'Жазылым картасы', radius:'радиус', empty:'Жазылым жоқ. /search арқылы орын қосыңыз.', all:'Барлық жазылымдар', del:'Жою', km:'км', refresh:'Жаңарту', fire:'Өрт', frp:'қуаттылық', ok:'Дайын', confirm:'Бұл жазылымды жою ма?' }
};
function haptic() { if (tg && tg.HapticFeedback) tg.HapticFeedback.impactOccurred('light'); }
function toast(message) {
  var el = document.getElementById('toast');
  el.textContent = message;
  el.className = 'toast show';
  setTimeout(function() { el.className = 'toast'; }, 1800);
}
function api(path, options) {
  options = options || {};
  if (!initData) return Promise.reject(new Error('Нет initData — откройте через Menu'));
  var headers = { 'Content-Type':'application/json', 'X-Telegram-Init-Data':initData };
  return fetch(path, { method:options.method || 'GET', headers:headers }).then(function(r) {
    return r.json().then(function(body) {
      if (!r.ok) { var e = new Error('HTTP ' + r.status); e.detail = body.error || ''; throw e; }
      return body;
    });
  });
}
var map = L.map('map').setView([48.5, 68], 4);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom:18, attribution:'© OpenStreetMap contributors' }).addTo(map);
var layers = {};
var fireLayer = L.layerGroup().addTo(map);
var lang = 'ru';
function t(key) { return LABELS[lang][key]; }
function select(id) {
  haptic();
  Object.keys(layers).forEach(function(key) {
    layers[key].setStyle({ color: String(key) === String(id) ? '#0d47a1' : '#c62828' });
  });
  var item = layers[id];
  if (item) map.flyTo(item.getLatLng(), Math.max(map.getZoom(), 9), { duration:0.65 });
}
function renderFires(fires) {
  fireLayer.clearLayers();
  (fires || []).forEach(function(fire) {
    L.circleMarker([fire.lat, fire.lon], {
      radius:7, color:'#fff', weight:1.5, fillColor:'#ff7043', fillOpacity:0.9
    }).addTo(fireLayer).bindPopup(t('fire') + ' · ' + t('frp') + ': ' + Math.round(fire.max_frp || 0) + ' MW<br>' + fire.acquired_at);
  });
}
function render(data) {
  lang = data.language === 'kk' ? 'kk' : 'ru';
  document.getElementById('title').textContent = t('map');
  document.getElementById('fit').textContent = t('all');
  document.getElementById('refresh').textContent = t('refresh');
  var list = document.getElementById('list');
  list.innerHTML = '';
  if (!data.subscriptions.length) {
    list.innerHTML = '<div class="empty">' + t('empty') + '</div>';
    return;
  }
  var bounds = [];
  data.subscriptions.forEach(function(sub) {
    var circle = L.circle([sub.lat, sub.lon], {
      radius:sub.radius_km * 1000, color:'#c62828', weight:2, fillOpacity:0.12
    }).addTo(map).bindPopup(sub.name + ' · ' + sub.radius_km + ' ' + t('km'));
    layers[sub.id] = circle;
    bounds.push([sub.lat, sub.lon]);
    var row = document.createElement('div');
    row.className = 'sub';
    row.onclick = function() { select(sub.id); };
    var info = document.createElement('div');
    info.className = 'grow';
    info.innerHTML = '<b>' + sub.name + '</b><small>' + t('radius') + ': ' + sub.radius_km + ' ' + t('km') + '</small>';
    var del = document.createElement('button');
    del.className = 'danger';
    del.textContent = t('del');
    del.onclick = function(e) {
      e.stopPropagation();
      var remove = function() {
        api('/api/subscriptions/' + sub.id + '/delete', { method:'POST' }).then(function() {
          haptic();
          map.removeLayer(circle);
          delete layers[sub.id];
          row.style.opacity = '0';
          setTimeout(function() { row.remove(); }, 180);
          toast(t('ok'));
        });
      };
      if (tg && tg.showConfirm) tg.showConfirm(t('confirm'), remove);
      else remove();
    };
    row.appendChild(info); row.appendChild(del); list.appendChild(row);
  });
  map.fitBounds(bounds, { padding:[40,40], maxZoom:11 });
}
function load() {
  document.getElementById('list').innerHTML = '<div class="skeleton"></div><div class="skeleton"></div>';
  Promise.all([
    api('/api/subscriptions'),
    api('/api/fires').catch(function() { return { fires:[] }; })
  ]).then(function(results) {
    render(results[0]);
    renderFires(results[1].fires);
  }).catch(function(e) {
    var detail = e.detail ? (': ' + e.detail) : '';
    document.getElementById('list').innerHTML = '<div class="empty">Ошибка: ' + e.message + detail + '</div>';
  });
}
document.getElementById('fit').onclick = function() {
  haptic();
  var items = Object.keys(layers).map(function(key) { return layers[key]; });
  if (items.length) map.fitBounds(L.featureGroup(items).getBounds(), { padding:[40,40] });
};
document.getElementById('refresh').onclick = function() { haptic(); load(); };
load();
</script>
</body>
</html>`;
