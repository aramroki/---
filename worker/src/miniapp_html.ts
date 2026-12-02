// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Страница Mini App (встроена в Worker, без отдельного статического хоста).

export const MINIAPP_HTML = `<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>СтепьСигнал — карта подписок</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
:root { --accent:#1565c0; --bg:#f5f7fa; }
* { box-sizing:border-box; }
body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:var(--bg); color:#1c2530; }
header { padding:12px 16px; background:var(--accent); color:#fff; font-weight:600; }
#map { height:58vh; min-height:340px; }
.panel { padding:12px 16px 20px; }
button { border:0; border-radius:8px; padding:9px 13px; background:var(--accent); color:#fff; font-weight:600; cursor:pointer; }
button.danger { background:#c62828; }
.sub { display:flex; align-items:center; gap:8px; padding:10px; margin:6px 0; background:#fff; border-radius:10px; box-shadow:0 1px 3px #0002; }
.sub.active { outline:2px solid var(--accent); }
.sub .grow { flex:1; }
.sub small { color:#667; display:block; }
.empty { padding:20px; text-align:center; color:#667; }
footer { padding:10px 16px 24px; font-size:12px; color:#667; }
</style>
</head>
<body>
<header>СтепьСигнал · <span id="title">Карта подписок</span></header>
<div id="map"></div>
<div class="panel">
  <button id="fit">Все подписки</button>
  <div id="list"></div>
</div>
<footer>Это не замена 112. При опасности звоните 112. © OpenStreetMap contributors</footer>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
var initData = (window.Telegram && window.Telegram.WebApp) ? window.Telegram.WebApp.initData : '';
if (window.Telegram && window.Telegram.WebApp) {
  window.Telegram.WebApp.ready();
  window.Telegram.WebApp.expand();
}
var LABELS = {
  ru: { map:'Карта подписок', radius:'радиус', empty:'Подписок нет. Добавьте место через /search.', all:'Все подписки', del:'Удалить', km:'км' },
  kk: { map:'Жазылым картасы', radius:'радиус', empty:'Жазылым жоқ. /search арқылы орын қосыңыз.', all:'Барлық жазылымдар', del:'Жою', km:'км' }
};
function api(path, options) {
  options = options || {};
  if (!initData) return Promise.reject(new Error('Нет initData — откройте приложение кнопкой Menu в Telegram'));
  var headers = { 'Content-Type':'application/json', 'X-Telegram-Init-Data':initData };
  return fetch(path, { method:options.method || 'GET', headers:headers }).then(function(r) {
    return r.json().then(function(body) {
      if (!r.ok) {
        var error = new Error('HTTP ' + r.status);
        error.detail = body.error || '';
        throw error;
      }
      return body;
    });
  });
}
var map = L.map('map').setView([48.5, 68], 4);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom:18, attribution:'© OpenStreetMap contributors'
}).addTo(map);
var layers = {};
var lang = 'ru';
function select(id) {
  Object.keys(layers).forEach(function(key) {
    layers[key].setStyle({ color: String(key) === String(id) ? '#0d47a1' : '#c62828' });
  });
  var item = layers[id];
  if (item) map.flyTo(item.getLatLng(), Math.max(map.getZoom(), 9), { duration:0.5 });
}
function render(data) {
  lang = data.language === 'kk' ? 'kk' : 'ru';
  var t = LABELS[lang];
  document.getElementById('title').textContent = t.map;
  document.getElementById('fit').textContent = t.all;
  var list = document.getElementById('list');
  list.innerHTML = '';
  if (!data.subscriptions.length) {
    list.innerHTML = '<div class="empty">' + t.empty + '</div>';
    return;
  }
  var bounds = [];
  data.subscriptions.forEach(function(sub) {
    var circle = L.circle([sub.lat, sub.lon], {
      radius: sub.radius_km * 1000, color:'#c62828', weight:2, fillOpacity:0.12
    }).addTo(map).bindPopup(sub.name + ' · ' + sub.radius_km + ' ' + t.km);
    layers[sub.id] = circle;
    bounds.push([sub.lat, sub.lon]);
    var row = document.createElement('div');
    row.className = 'sub';
    row.onclick = function() { select(sub.id); };
    var info = document.createElement('div');
    info.className = 'grow';
    info.innerHTML = '<b>' + sub.name + '</b><small>' + t.radius + ': ' + sub.radius_km + ' ' + t.km + '</small>';
    var del = document.createElement('button');
    del.className = 'danger';
    del.textContent = t.del;
    del.onclick = function(e) {
      e.stopPropagation();
      api('/api/subscriptions/' + sub.id + '/delete', { method:'POST' }).then(function() {
        map.removeLayer(circle);
        delete layers[sub.id];
        row.remove();
      });
    };
    row.appendChild(info);
    row.appendChild(del);
    list.appendChild(row);
  });
  map.fitBounds(bounds, { padding:[40,40], maxZoom:11 });
}
document.getElementById('fit').onclick = function() {
  var items = Object.keys(layers).map(function(key) { return layers[key]; });
  if (items.length) map.fitBounds(L.featureGroup(items).getBounds(), { padding:[40,40] });
};
api('/api/subscriptions').then(render).catch(function(e) {
  var detail = e.detail ? (': ' + e.detail) : '';
  document.getElementById('list').innerHTML = '<div class="empty">Ошибка: ' + e.message + detail + '</div>';
});
</script>
</body>
</html>`;
