// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Минимальные тексты для первого этапа порта.

import type { Language } from './types';

const TEXTS: Record<Language, Record<string, string>> = {
  ru: {
    disclaimer: 'Это не замена 112. При опасности звоните 112.',
    start: 'Привет! Я «СтепьСигнал». Пришлю оповещение, если пожар рядом и ветер несёт огонь к вашему месту.',
    help: 'Команды: /start, /search, /my, /map, /coords, /lang, /stats, /about, /stop',
    about: '«СтепьСигнал» — дополнение к 112. Авторы: Айтхожин Амир, Матвеев Артём. 2026, Казахстан. MIT.',
    my_empty: 'У вас пока нет подписок.',
    my_title: 'Ваши подписки ({count}):',
    my_item: '{index}. {name} — {radius} км',
    stats_no_data: 'Табель точности пока пуст: backtest не запускался.',
    stopped: 'Все ваши данные удалены.',
    language_saved: 'Язык сохранён.',
    unknown: 'Не понял команду. Напишите /help.',
    map_link: 'Интерактивная карта подписок: {url}',
  },
  kk: {
    disclaimer: 'Бұл 112 алмастырушы емес. Қауіп төнгенде 112-ге қоңырау шалыңыз.',
    start: 'Сәлеметсіз бе! Мен «СтепьСигнал»-мын. Өрт жақын болып, жел оны сізге қарай апарса, хабарлаймын.',
    help: 'Командтар: /start, /search, /my, /map, /coords, /lang, /stats, /about, /stop',
    about: '«СтепьСигнал» — 112-ге қосымша. Авторлар: Айтхожин Амир, Матвеев Артём. 2026, Қазақстан. MIT.',
    my_empty: 'Сізде әлі жазылым жоқ.',
    my_title: 'Жазылымдарыңыз ({count}):',
    my_item: '{index}. {name} — {radius} км',
    stats_no_data: 'Дәлдік кестесі әлі бос: backtest іске асырылмады.',
    stopped: 'Барлық деректеріңіз жойылды.',
    language_saved: 'Тіл сақталды.',
    unknown: 'Команданы түсінбедім. /help жазыңыз.',
    map_link: 'Жазылымдардың интерактивті картасы: {url}',
  },
};

export function langFromTelegram(code?: string): Language {
  return code?.toLowerCase().startsWith('kk') ? 'kk' : 'ru';
}

export function t(language: Language, key: string, params: Record<string, string | number> = {}): string {
  let text = TEXTS[language][key] ?? TEXTS.ru[key] ?? key;
  for (const [name, value] of Object.entries(params)) {
    text = text.replaceAll(`{${name}}`, String(value));
  }
  return text;
}

export function note(language: Language, text: string): string {
  return `${text}\n\n${t(language, 'disclaimer')}`;
}
