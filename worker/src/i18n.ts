// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Тексты интерфейса Worker на RU/KZ.

import type { Language } from './types';

const TEXTS: Record<Language, Record<string, string>> = {
  ru: {
    disclaimer: 'Это не замена 112. При опасности звоните 112.',
    start: 'Привет! Я «СтепьСигнал». Пришлю оповещение, если пожар рядом и ветер несёт огонь к вашему месту.',
    help: 'Команды: /search, /location, /coords, /my, /map, /lang, /stats, /about, /stop',
    about: '«СтепьСигнал» — дополнение к 112. Авторы: Айтхожин Амир, Матвеев Артём. 2026, Казахстан. MIT.',
    my_empty: 'У вас пока нет подписок.',
    my_title: 'Ваши подписки ({count}):',
    my_item: '{index}. {name} — {radius} км',
    stats_no_data: 'Табель точности пока пуст: backtest не запускался.',
    stats_title: 'Табель точности:',
    stats_line: '{place}: кандидатов {c}, оповещений {a}, ночь {n}, ветер {w}, ложные {f}, пропуски {m}, задержка {d} ч',
    stats_note: 'Прочерк — нет размеченной истины. Проверенная точность не заявлена.',
    stats_live: 'Оповещения в реальном времени:',
    stats_live_line: 'сегодня: {today}, всего: {total}, по местам: {places}',
    stopped: 'Все ваши данные удалены.',
    language_saved: 'Язык сохранён.',
    unknown: 'Не понял команду. Напишите /help.',
    map_link: 'Интерактивная карта подписок:',
    map_button: 'Открыть карту',
    search_prompt: 'Введите название населённого пункта на русском или казахском:',
    search_no_results: 'Ничего не нашёл. Попробуйте /coords.',
    search_choose: 'Нашёл {count} вариантов. Выберите место:',
    more_results: 'Показаны первые 10 совпадений.',
    coords_prompt: 'Введите широту и долготу, например: 50.12 71.43',
    coords_invalid: 'Нужны два числа: широта (-90…90) и долгота (-180…180).',
    place_choose: 'Выберите место для подписки:',
    exact_point: 'Именно эта точка',
    radius_prompt: 'Радиус для «{name}» (по умолчанию {default} км):',
    radius_custom_prompt: 'Введите радиус от 10 до 50 км целым числом:',
    radius_invalid: 'Радиус — целое число от 10 до 50 км.',
    subscribed: 'Готово! «{name}», радиус {radius} км.',
    limit_reached: 'Лимит 5 подписок. Удалите одну через /my.',
    sub_deleted: 'Подписка удалена.',
    btn_delete: 'Удалить',
    btn_exact: 'Именно эта точка',
    btn_custom: 'Своё значение',
    alert_title: '🔥 Пожар рядом с «{place}»',
    alert_coords: 'Координаты: {lat}, {lon}',
    alert_distance: 'Расстояние: {distance} км, сторона: {side} ({bearing}°)',
    alert_weather: 'Ветер {wind} км/ч, влажность {humidity}%',
    alert_time: 'Засечка спутником: {time} UTC',
    alert_eta: 'Ориентировочно: {min}–{max} ч (требует калибровки)',
    alert_radius: 'Радиус подписки: {radius} км',
    dir_n: 'север', dir_ne: 'северо-восток', dir_e: 'восток', dir_se: 'юго-восток',
    dir_s: 'юг', dir_sw: 'юго-запад', dir_w: 'запад', dir_nw: 'северо-запад',
  },
  kk: {
    disclaimer: 'Бұл 112 алмастырушы емес. Қауіп төнгенде 112-ге қоңырау шалыңыз.',
    start: 'Сәлеметсіз бе! Мен «СтепьСигнал»-мын. Өрт жақын болып, жел оны сізге қарай апарса, хабарлаймын.',
    help: 'Командтар: /search, /location, /coords, /my, /map, /lang, /stats, /about, /stop',
    about: '«СтепьСигнал» — 112-ге қосымша. Авторлар: Айтхожин Амир, Матвеев Артём. 2026, Қазақстан. MIT.',
    my_empty: 'Сізде әлі жазылым жоқ.',
    my_title: 'Жазылымдарыңыз ({count}):',
    my_item: '{index}. {name} — {radius} км',
    stats_no_data: 'Дәлдік кестесі әлі бос: backtest іске асырылмады.',
    stats_title: 'Дәлдік кестесі:',
    stats_line: '{place}: үміткер {c}, хабарлама {a}, түн {n}, жел {w}, жалған {f}, өткізіп {m}, кешігу {d} сағ',
    stats_note: 'Сызықша — нақты дерек жоқ. Тексерілген дәлдік жарияланбады.',
    stats_live: 'Нақты уақыттағы хабарламалар:',
    stats_live_line: 'бүгін: {today}, барлығы: {total}, орындар бойынша: {places}',
    stopped: 'Барлық деректеріңіз жойылды.',
    language_saved: 'Тіл сақталды.',
    unknown: 'Команданы түсінбедім. /help жазыңыз.',
    map_link: 'Жазылымдардың интерактивті картасы:',
    map_button: 'Картаны ашу',
    search_prompt: 'Елді мекеннің атауын орыс немесе қазақ тілінде енгізіңіз:',
    search_no_results: 'Ештеңе таппадым. /coords пайдаланыңыз.',
    search_choose: '{count} нұсқа табылды. Орынды таңдаңыз:',
    more_results: 'Алғашқы 10 сәйкестік көрсетілді.',
    coords_prompt: 'Ендік пен ұзындықты енгізіңіз, мысалы: 50.12 71.43',
    coords_invalid: 'Екі сан керек: ендік (-90…90) және ұзындық (-180…180).',
    place_choose: 'Жазылу үшін орынды таңдаңыз:',
    exact_point: 'Дәл осы нүкте',
    radius_prompt: '«{name}» үшін радиус (әдетте {default} км):',
    radius_custom_prompt: '10 мен 50 км аралығындағы бүтін сан енгізіңіз:',
    radius_invalid: 'Радиус 10 мен 50 км аралығындағы бүтін сан.',
    subscribed: 'Дайын! «{name}», радиус {radius} км.',
    limit_reached: '5 жазылым лимиті. /my арқылы бірін өшіріңіз.',
    sub_deleted: 'Жазылым жойылды.',
    btn_delete: 'Жою',
    btn_exact: 'Дәл осы нүкте',
    btn_custom: 'Өз мәні',
    alert_title: '🔥 {place} маңында өрт',
    alert_coords: 'Координаттары: {lat}, {lon}',
    alert_distance: 'Қашықтығы: {distance} км, бағыты: {side} ({bearing}°)',
    alert_weather: 'Жел {wind} км/сағ, ылғалдылық {humidity}%',
    alert_time: 'Серникпен тіркелгені: {time} UTC',
    alert_eta: 'Болжамды: {min}–{max} сағ (калибровка қажет)',
    alert_radius: 'Жазылым радиусы: {radius} км',
    dir_n: 'солтүстік', dir_ne: 'солтүстік-шығыс', dir_e: 'шығыс', dir_se: 'оңтүстік-шығыс',
    dir_s: 'оңтүстік', dir_sw: 'оңтүстік-батыс', dir_w: 'батыс', dir_nw: 'солтүстік-батыс',
  },
};

export function langFromTelegram(code?: string): Language {
  return code?.toLowerCase().startsWith('kk') ? 'kk' : 'ru';
}

export function t(
  language: Language,
  key: string,
  params: Record<string, string | number> = {},
): string {
  let text = TEXTS[language][key] ?? TEXTS.ru[key] ?? key;
  for (const [name, value] of Object.entries(params)) {
    text = text.replaceAll(`{${name}}`, String(value));
  }
  return text;
}

export function note(language: Language, text: string): string {
  return `${text}\n\n${t(language, 'disclaimer')}`;
}
