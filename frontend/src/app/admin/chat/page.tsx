"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AdminLayout } from "@/components/admin/AdminLayout";
import { useAdminGuard } from "@/hooks/useAdminGuard";
import { useTranslation } from "@/i18n/LocaleProvider";
import { adminListChatSessions } from "@/lib/api";

export default function AdminChatSessionsPage() {
  const ready = useAdminGuard();
  const { t } = useTranslation();
  const [rows, setRows] = useState<Awaited<ReturnType<typeof adminListChatSessions>> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [completedFilter, setCompletedFilter] = useState<"" | "true" | "false">("");

  const load = useCallback(async () => {
    try {
      setRows(
        await adminListChatSessions({
          q: search.trim() || undefined,
          completed: completedFilter === "" ? undefined : completedFilter === "true",
        }),
      );
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : t("admin.loadFailed"));
      setRows(null);
    }
  }, [search, completedFilter, t]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  if (!ready) {
    return <div className="flex min-h-screen items-center justify-center text-ink-muted">{t("admin.loading")}</div>;
  }

  return (
    <AdminLayout>
      <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="page-title">{t("admin.sessionsTitle")}</h1>
          <p className="page-subtitle">{t("admin.sessionsSubtitle")}</p>
        </div>
        <button type="button" onClick={() => void load()} className="btn-secondary">
          {t("common.refresh")}
        </button>
      </header>

      <div className="mb-4 flex flex-wrap gap-3">
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={t("admin.searchSessions")}
          className="input-field max-w-xs"
        />
        <select
          value={completedFilter}
          onChange={(e) => setCompletedFilter(e.target.value as "" | "true" | "false")}
          className="input-field max-w-[180px]"
        >
          <option value="">{t("admin.allSessions")}</option>
          <option value="true">{t("admin.completed")}</option>
          <option value="false">{t("admin.inProgress")}</option>
        </select>
      </div>

      {error && (
        <p className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">{error}</p>
      )}

      <div className="glass-card overflow-hidden !p-0">
        <table className="min-w-full divide-y divide-lavender-100 text-sm">
          <thead className="bg-lavender-50/80">
            <tr>
              <th className="px-4 py-3 text-left font-bold text-ink">{t("admin.session")}</th>
              <th className="px-4 py-3 text-left font-bold text-ink">{t("admin.contact")}</th>
              <th className="px-4 py-3 text-left font-bold text-ink">{t("admin.user")}</th>
              <th className="px-4 py-3 text-left font-bold text-ink">{t("admin.progress")}</th>
              <th className="px-4 py-3 text-left font-bold text-ink">{t("admin.saveData")}</th>
              <th className="px-4 py-3 text-right font-bold text-ink">{t("common.actions")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-lavender-50 bg-white/50">
            {rows?.map((s) => (
              <tr key={s.session_id} className="hover:bg-lavender-50/40">
                <td className="px-4 py-3 font-mono">#{s.session_id}</td>
                <td className="px-4 py-3">
                  <p className="font-medium text-ink">{s.contact_email ?? "—"}</p>
                  {s.intro_name && <p className="text-xs text-ink-muted">{s.intro_name}</p>}
                </td>
                <td className="px-4 py-3 font-mono text-ink-muted">{s.user_id ?? t("admin.anon")}</td>
                <td className="px-4 py-3">
                  <span className={s.completed ? "font-bold text-mint-700" : "text-ink-muted"}>
                    {s.answered_count}/{s.question_total}
                    {s.completed ? " ✓" : ""}
                  </span>
                </td>
                <td className="px-4 py-3 text-xs font-semibold text-ink-muted">
                  {s.save_data_opt_in === null ? "—" : s.save_data_opt_in ? t("admin.yes") : t("admin.no")}
                </td>
                <td className="px-4 py-3 text-right">
                  <Link href={`/admin/chat/${s.session_id}`} className="font-bold text-lavender-600 hover:underline">
                    {t("admin.reviewEdit")}
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows?.length === 0 && <p className="p-6 text-center font-medium text-ink-muted">{t("admin.noSessions")}</p>}
      </div>
    </AdminLayout>
  );
}
