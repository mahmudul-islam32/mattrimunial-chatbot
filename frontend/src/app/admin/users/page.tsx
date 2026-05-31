"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { AdminLayout } from "@/components/admin/AdminLayout";
import { useAdminGuard } from "@/hooks/useAdminGuard";
import { useTranslation } from "@/i18n/LocaleProvider";
import { adminDeleteEmailUser, adminListEmailUsers, adminSetEmailUserVerified } from "@/lib/api";

export default function AdminUsersPage() {
  const ready = useAdminGuard();
  const { t } = useTranslation();
  const [rows, setRows] = useState<Awaited<ReturnType<typeof adminListEmailUsers>> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState<number | null>(null);

  const load = useCallback(async () => {
    try {
      setRows(await adminListEmailUsers({ q: search.trim() || undefined }));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : t("admin.loadUsersFailed"));
      setRows(null);
    }
  }, [search, t]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  const filtered = useMemo(() => rows ?? [], [rows]);

  const toggleVerify = async (id: number, verified: boolean) => {
    setBusy(id);
    try {
      await adminSetEmailUserVerified(id, verified);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : t("admin.updateFailed"));
    } finally {
      setBusy(null);
    }
  };

  const remove = async (id: number, email: string) => {
    if (!window.confirm(t("admin.deleteUserConfirm", { email }))) return;
    setBusy(id);
    try {
      await adminDeleteEmailUser(id);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : t("admin.deleteFailed"));
    } finally {
      setBusy(null);
    }
  };

  if (!ready) {
    return <div className="flex min-h-screen items-center justify-center text-ink-muted">{t("admin.loading")}</div>;
  }

  return (
    <AdminLayout>
      <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="page-title">{t("admin.usersTitle")}</h1>
          <p className="page-subtitle">{t("admin.usersSubtitle")}</p>
        </div>
        <button type="button" onClick={() => void load()} className="btn-secondary">
          {t("common.refresh")}
        </button>
      </header>

      <input
        type="search"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder={t("admin.searchUsers")}
        className="input-field mb-4 max-w-md"
      />

      {error && (
        <p className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">{error}</p>
      )}

      <div className="glass-card overflow-hidden !p-0">
        <table className="min-w-full divide-y divide-lavender-100 text-sm">
          <thead className="bg-lavender-50/80">
            <tr>
              <th className="px-4 py-3 text-left font-bold text-ink">ID</th>
              <th className="px-4 py-3 text-left font-bold text-ink">{t("common.email")}</th>
              <th className="px-4 py-3 text-left font-bold text-ink">{t("admin.biodataProgress")}</th>
              <th className="px-4 py-3 text-left font-bold text-ink">{t("admin.sessions")}</th>
              <th className="px-4 py-3 text-left font-bold text-ink">Status</th>
              <th className="px-4 py-3 text-right font-bold text-ink">{t("common.actions")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-lavender-50 bg-white/50">
            {filtered.map((u) => (
              <tr key={u.id} className="align-middle hover:bg-lavender-50/40">
                <td className="px-4 py-3 font-mono">{u.id}</td>
                <td className="px-4 py-3">
                  <p className="font-medium text-ink">{u.email}</p>
                </td>
                <td className="px-4 py-3 text-ink-muted">
                  {u.answered_count}/{u.question_total}
                </td>
                <td className="px-4 py-3 font-mono text-ink-muted">{u.session_count}</td>
                <td className="px-4 py-3">
                  {u.is_verified ? (
                    <span className="rounded-full bg-mint-100 px-2.5 py-0.5 text-xs font-bold text-mint-700">
                      {t("admin.verified")}
                    </span>
                  ) : (
                    <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-800">
                      {t("admin.pending")}
                    </span>
                  )}
                </td>
                <td className="px-4 py-3">
                  <div className="flex flex-wrap items-center justify-end gap-2">
                    <Link href={`/admin/users/${u.id}`} className="font-bold text-lavender-600 hover:underline">
                      {t("admin.open")}
                    </Link>
                    <button
                      type="button"
                      disabled={busy === u.id}
                      onClick={() => void toggleVerify(u.id, !u.is_verified)}
                      className="text-xs font-bold text-mint-700 hover:underline disabled:opacity-40"
                    >
                      {u.is_verified ? t("admin.revoke") : t("admin.verify")}
                    </button>
                    <button
                      type="button"
                      disabled={busy === u.id}
                      onClick={() => void remove(u.id, u.email)}
                      className="text-xs font-bold text-rose-600 hover:underline disabled:opacity-40"
                    >
                      {t("common.delete")}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && <p className="p-6 text-center font-medium text-ink-muted">{t("admin.noUsers")}</p>}
      </div>
    </AdminLayout>
  );
}
