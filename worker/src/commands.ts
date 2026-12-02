// СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
// Разбор команды Telegram с учётом слеша и упоминания бота.

export function parseCommand(text: string): { command: string; args: string[] } {
  const [first, ...args] = text.trim().split(/\s+/);
  return {
    command: (first || '').replace(/^\//, '').split('@')[0].toLowerCase(),
    args,
  };
}
