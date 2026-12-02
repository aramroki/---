// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Inline-клавиатуры для выбора места и радиуса.

import { t } from './i18n';
import type { Language, Place, Subscription } from './types';

export function placeKeyboard(places: Place[], language: Language, exact = false): Record<string, unknown> {
  const rows: Record<string, string>[][] = places.map((place, index) => [
    {
      text: `${place.name} (${place.region ?? '—'}, ${place.district ?? '—'})`.slice(0, 60),
      callback_data: `place:${index}`,
    },
  ]);
  if (exact) {
    rows.push([{ text: t(language, 'btn_exact'), callback_data: 'exact:0' }]);
  }
  return { inline_keyboard: rows };
}

export function radiusKeyboard(language: Language): Record<string, unknown> {
  return {
    inline_keyboard: [
      [
        { text: '10 км', callback_data: 'radius:10' },
        { text: '25 км', callback_data: 'radius:25' },
        { text: '50 км', callback_data: 'radius:50' },
      ],
      [{ text: t(language, 'btn_custom'), callback_data: 'radius:custom' }],
    ],
  };
}

export function subscriptionsKeyboard(
  subscriptions: Subscription[],
  language: Language,
): Record<string, unknown> {
  return {
    inline_keyboard: subscriptions.map((item) => [
      {
        text: `${t(language, 'btn_delete')}: ${item.name}`,
        callback_data: `subdel:${item.id}`,
      },
    ]),
  };
}
