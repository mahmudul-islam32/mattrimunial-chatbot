import type { Messages } from "./messages/en";
import { bn } from "./messages/bn";
import { en } from "./messages/en";
import type { Locale } from "./types";

export type { Messages };

const catalogs: Record<Locale, Messages> = { en, bn };

export function getMessages(locale: Locale): Messages {
  return catalogs[locale] ?? en;
}

export function translate(
  messages: Messages,
  key: string,
  params?: Record<string, string | number>,
): string {
  const parts = key.split(".");
  let cur: unknown = messages;
  for (const part of parts) {
    if (cur && typeof cur === "object" && part in (cur as object)) {
      cur = (cur as Record<string, unknown>)[part];
    } else {
      return key;
    }
  }
  if (typeof cur !== "string") return key;
  if (!params) return cur;
  return cur.replace(/\{(\w+)\}/g, (_, k: string) => String(params[k] ?? `{${k}}`));
}
