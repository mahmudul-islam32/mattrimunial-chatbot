"use client";

import { LOCALES } from "@/i18n/types";
import { useTranslation } from "@/i18n/LocaleProvider";

type Props = {
  compact?: boolean;
  className?: string;
};

export function LanguageSwitcher({ compact, className = "" }: Props) {
  const { locale, setLocale } = useTranslation();

  return (
    <div className={`flex items-center gap-1 rounded-2xl border border-lavender-100 bg-white/90 p-1 shadow-sm ${className}`}>
      {LOCALES.map((l) => (
        <button
          key={l.code}
          type="button"
          onClick={() => setLocale(l.code)}
          className={`rounded-xl px-2.5 py-1.5 text-xs font-bold transition ${
            locale === l.code
              ? "bg-gradient-to-r from-lavender-400 to-blossom-400 text-white shadow-bubble"
              : "text-ink-muted hover:bg-lavender-50 hover:text-ink"
          }`}
          aria-pressed={locale === l.code}
          aria-label={l.label}
        >
          {compact ? l.code.toUpperCase() : l.native}
        </button>
      ))}
    </div>
  );
}
