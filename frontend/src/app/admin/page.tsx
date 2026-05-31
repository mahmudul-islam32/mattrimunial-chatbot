"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AdminLayout } from "@/components/admin/AdminLayout";
import { useAdminGuard } from "@/hooks/useAdminGuard";
import { useTranslation } from "@/i18n/LocaleProvider";
import {
  adminListChatSessions,
  adminListConnectionRequests,
  adminListEmailUsers,
} from "@/lib/api";

export default function AdminDashboardPage() {
  const ready = useAdminGuard();
  const { t } = useTranslation();
  const [stats, setStats] = useState({
    users: 0,
    verified: 0,
    sessions: 0,
    completedSessions: 0,
    pendingRequests: 0,
  });
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [users, sessions, pending] = await Promise.all([
        adminListEmailUsers(),
        adminListChatSessions(),
        adminListConnectionRequests("pending"),
      ]);
      setStats({
        users: users.length,
        verified: users.filter((u) => u.is_verified).length,
        sessions: sessions.length,
        completedSessions: sessions.filter((s) => s.completed).length,
        pendingRequests: pending.length,
      });
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : t("admin.dashboardFailed"));
    }
  }, [t]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  if (!ready) {
    return <div className="flex min-h-screen items-center justify-center text-ink-muted">{t("admin.loading")}</div>;
  }

  const cards = [
    { label: t("admin.registeredUsers"), value: stats.users, href: "/admin/users", color: "from-blossom-100 to-white" },
    { label: t("admin.verifiedUsers"), value: stats.verified, href: "/admin/users", color: "from-mint-100 to-white" },
    { label: t("admin.chatSessions"), value: stats.sessions, href: "/admin/chat", color: "from-sky-100 to-white" },
    { label: t("admin.completedChats"), value: stats.completedSessions, href: "/admin/chat", color: "from-lavender-100 to-white" },
    { label: t("admin.pendingRequests"), value: stats.pendingRequests, href: "/admin/requests", color: "from-amber-100 to-white" },
  ];

  return (
    <AdminLayout>
      <header className="mb-8">
        <h1 className="page-title">{t("admin.dashboardTitle")}</h1>
        <p className="page-subtitle">{t("admin.dashboardSubtitle")}</p>
      </header>

      {error && (
        <p className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">{error}</p>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {cards.map((c) => (
          <Link
            key={c.label}
            href={c.href}
            className={`glass-card bg-gradient-to-br ${c.color} p-6 transition hover:shadow-lg`}
          >
            <p className="text-sm font-bold text-ink-muted">{c.label}</p>
            <p className="mt-2 font-display text-4xl font-semibold text-ink">{c.value}</p>
          </Link>
        ))}
      </div>

      <section className="glass-card mt-10 p-6">
        <h2 className="font-display text-lg font-semibold text-ink">{t("admin.quickActions")}</h2>
        <div className="mt-4 flex flex-wrap gap-3">
          <Link href="/admin/users" className="btn-primary">
            {t("admin.reviewUsers")}
          </Link>
          <Link href="/admin/chat" className="btn-secondary">
            {t("admin.browseSessions")}
          </Link>
          <Link href="/admin/requests" className="btn-secondary">
            {t("admin.handleRequests")}
          </Link>
          <button type="button" onClick={() => void load()} className="btn-secondary">
            {t("admin.refreshStats")}
          </button>
        </div>
      </section>
    </AdminLayout>
  );
}
