// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Cloudflare Worker: Telegram webhook + базовые команды (этап 1 порта).

import { deleteUser, ensureUser, getLanguage, listSubscriptions, setLanguage } from './db';
import { langFromTelegram, note, t } from './i18n';
import { callTelegram, commandMenu, sendMessage } from './telegram';
import type { Env, Language, MessageUpdate } from './types';

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

async function answer(env: Env, chatId: number, language: Language, text: string): Promise<void> {
  await sendMessage(env, chatId, note(language, text));
}

async function handleCommand(
  env: Env,
  chatId: number,
  fromLanguage: string | undefined,
  rawText: string,
): Promise<void> {
  const [rawCommand, ...args] = rawText.trim().split(/\s+/);
  const command = (rawCommand || '').split('@')[0].toLowerCase();
  await ensureUser(env, chatId, langFromTelegram(fromLanguage));
  const language = await getLanguage(env, chatId);

  switch (command) {
    case '/start':
      await sendMessage(env, chatId, note(language, t(language, 'start')), commandMenu());
      break;
    case '/help':
      await answer(env, chatId, language, t(language, 'help'));
      break;
    case '/about':
      await answer(env, chatId, language, t(language, 'about'));
      break;
    case '/stats':
      await answer(env, chatId, language, t(language, 'stats_no_data'));
      break;
    case '/my': {
      const items = await listSubscriptions(env, chatId);
      if (!items.length) {
        await answer(env, chatId, language, t(language, 'my_empty'));
        break;
      }
      const lines = [t(language, 'my_title', { count: items.length })];
      items.forEach((item, index) => {
        lines.push(t(language, 'my_item', { index: index + 1, name: item.name, radius: item.radius_km }));
      });
      await answer(env, chatId, language, lines.join('\n'));
      break;
    }
    case '/stop':
      await deleteUser(env, chatId);
      await answer(env, chatId, language, t(language, 'stopped'));
      break;
    case '/lang': {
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
    case '/map': {
      const url = env.MINIAPP_URL;
      await answer(
        env,
        chatId,
        language,
        url ? t(language, 'map_link', { url }) : 'Mini App пока не настроен',
      );
      break;
    }
    default:
      await answer(env, chatId, language, t(language, 'unknown'));
  }
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);

    if (url.pathname === '/health') {
      return json({ ok: true });
    }

    const expectedPath = `/webhook/${env.WEBHOOK_SECRET}`;
    if (url.pathname !== expectedPath || request.method !== 'POST') {
      return new Response('StepSignal Worker', { status: 200 });
    }
    if (!env.BOT_TOKEN || !env.WEBHOOK_SECRET) {
      return json({ error: 'missing secrets' }, 500);
    }

    const update = (await request.json()) as MessageUpdate;
    const message = update.message;
    if (message?.text) {
      await handleCommand(env, message.chat.id, message.from?.language_code, message.text);
    } else if (update.callback_query) {
      const query = update.callback_query;
      const data = query.data || '';
      await callTelegram(env.BOT_TOKEN, 'answerCallbackQuery', { callback_query_id: query.id });
      if (data.startsWith('lang:') && query.message) {
        const language = data.split(':')[1] === 'kk' ? 'kk' : 'ru';
        await setLanguage(env, query.from.id, language);
        await answer(env, query.message.chat.id, language, t(language, 'language_saved'));
      }
    }
    return json({ ok: true });
  },
};
