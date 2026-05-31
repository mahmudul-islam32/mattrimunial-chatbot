"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { useTranslation } from "@/i18n/LocaleProvider";
import { clearToken } from "@/lib/api";

export function AdminLayout({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { t } = useTranslation();

  const NAV = [
    { href: "/admin", label: t("admin.overview"), icon: "📊" },
    { href: "/admin/users", label: t("admin.users"), icon: "👥" },
    { href: "/admin/chat", label: t("admin.chatSessions"), icon: "💬" },
    { href: "/admin/requests", label: t("admin.requests"), icon: "💌" },
  ];

  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 flex h-screen w-60 shrink-0 flex-col border-r border-lavender-100 bg-white/90 backdrop-blur-md">
        <div className="border-b border-lavender-100 px-5 py-5">
          <Link href="/admin" className="font-display text-lg font-semibold text-ink">
            {t("admin.crm")}
          </Link>
          <p className="mt-1 text-xs font-medium text-ink-muted">{t("admin.console")}</p>
          <div className="mt-3">
            <LanguageSwitcher compact />
          </div>
        </div>
        <nav className="flex-1 space-y-1 p-3">
          {NAV.map((item) => {
            const active =
              item.href === "/admin"
                ? pathname === "/admin"
                : pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-bold transition ${
                  active
                    ? "bg-gradient-to-r from-lavender-100 to-blossom-50 text-lavender-800 shadow-bubble"
                    : "text-ink-muted hover:bg-lavender-50 hover:text-ink"
                }`}
              >
                <span aria-hidden>{item.icon}</span>
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="space-y-2 border-t border-lavender-100 p-3">
          <Link href="/chat" className="block rounded-xl px-3 py-2 text-xs font-bold text-ink-muted hover:bg-lavender-50">
            {t("admin.publicChat")}
          </Link>
          <button
            type="button"
            onClick={() => {
              clearToken();
              router.push("/admin/login");
            }}
            className="w-full rounded-xl px-3 py-2 text-left text-xs font-bold text-rose-600 hover:bg-rose-50"
          >
            {t("admin.signOut")}
          </button>
        </div>
      </aside>
      <div className="min-w-0 flex-1 px-6 py-8 lg:px-10">{children}</div>
    </div>
  );
}
