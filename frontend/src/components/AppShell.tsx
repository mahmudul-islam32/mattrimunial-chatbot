"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { useTranslation } from "@/i18n/LocaleProvider";

type AppShellProps = {
  children: ReactNode;
  narrow?: boolean;
  hideNav?: boolean;
};

export function AppShell({ children, narrow, hideNav }: AppShellProps) {
  const { t } = useTranslation();

  return (
    <div className="flex min-h-screen flex-col">
      {!hideNav && (
        <header className="sticky top-0 z-30 border-b border-white/60 bg-white/70 px-4 py-3 backdrop-blur-md">
          <div className="mx-auto flex max-w-5xl items-center justify-between gap-4">
            <Link href="/chat" className="group flex items-center gap-2.5">
              <span
                className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-blossom-300 to-lavender-400 text-lg shadow-bubble transition group-hover:scale-105"
                aria-hidden
              >
                💕
              </span>
              <span>
                <span className="font-display text-lg font-semibold text-ink">{t("nav.brand")}</span>
                <span className="block text-xs font-medium text-ink-muted">{t("nav.tagline")}</span>
              </span>
            </Link>
            <nav className="flex flex-wrap items-center gap-2 text-sm">
              <LanguageSwitcher compact />
              <Link href="/chat" className="btn-secondary !py-2 !text-xs">
                {t("nav.chat")}
              </Link>
              <Link
                href="/login"
                className="hidden rounded-2xl px-3 py-2 font-bold text-ink-muted transition hover:bg-lavender-50 hover:text-lavender-700 sm:inline"
              >
                {t("nav.signIn")}
              </Link>
              <Link href="/register" className="btn-primary !py-2 !text-xs">
                {t("nav.join")}
              </Link>
            </nav>
          </div>
        </header>
      )}
      <main className={`mx-auto w-full flex-1 px-4 py-8 sm:px-6 ${narrow ? "max-w-md" : "max-w-5xl"}`}>
        {children}
      </main>
    </div>
  );
}
