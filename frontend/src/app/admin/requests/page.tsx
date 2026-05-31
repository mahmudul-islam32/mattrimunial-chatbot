"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AdminLayout } from "@/components/admin/AdminLayout";
import { useAdminGuard } from "@/hooks/useAdminGuard";
import { adminListConnectionRequests, adminPatchConnectionRequest } from "@/lib/api";

export default function AdminRequestsPage() {
  const ready = useAdminGuard();
  const [requests, setRequests] = useState<Awaited<ReturnType<typeof adminListConnectionRequests>> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reqFilter, setReqFilter] = useState("pending");

  const load = useCallback(async () => {
    try {
      setRequests(await adminListConnectionRequests(reqFilter === "all" ? undefined : reqFilter));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
      setRequests(null);
    }
  }, [reqFilter]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  if (!ready) {
    return <div className="flex min-h-screen items-center justify-center text-ink-muted">Loading…</div>;
  }

  return (
    <AdminLayout>
      <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="page-title">Connection requests</h1>
          <p className="page-subtitle">Requests sent from chat after matches are shown.</p>
        </div>
        <select value={reqFilter} onChange={(e) => setReqFilter(e.target.value)} className="input-field max-w-[180px]">
          <option value="pending">Pending</option>
          <option value="accepted">Accepted</option>
          <option value="rejected">Rejected</option>
          <option value="all">All</option>
        </select>
      </header>

      {error && (
        <p className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">{error}</p>
      )}

      <div className="glass-card overflow-hidden !p-0">
        <table className="min-w-full divide-y divide-lavender-100 text-sm">
          <thead className="bg-lavender-50/80">
            <tr>
              <th className="px-4 py-3 text-left font-bold text-ink">ID</th>
              <th className="px-4 py-3 text-left font-bold text-ink">Session</th>
              <th className="px-4 py-3 text-left font-bold text-ink">Target</th>
              <th className="px-4 py-3 text-left font-bold text-ink">Status</th>
              <th className="px-4 py-3 text-left font-bold text-ink">Note</th>
              <th className="px-4 py-3 text-right font-bold text-ink">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-lavender-50 bg-white/50">
            {requests?.map((r) => (
              <tr key={r.id} className="align-top hover:bg-lavender-50/40">
                <td className="px-4 py-3 font-mono">{r.id}</td>
                <td className="px-4 py-3">
                  <Link href={`/admin/chat/${r.session_id}`} className="font-bold text-lavender-600 hover:underline">
                    #{r.session_id}
                  </Link>
                  <p className="text-xs text-ink-muted">user {r.session_user_id ?? "anon"}</p>
                </td>
                <td className="px-4 py-3 font-mono">{r.target_user_id}</td>
                <td className="px-4 py-3 capitalize">{r.status}</td>
                <td className="max-w-xs px-4 py-3 text-ink-muted">
                  {r.note || "—"}
                  {r.admin_note && <p className="mt-1 text-xs">Staff: {r.admin_note}</p>}
                </td>
                <td className="px-4 py-3 text-right">
                  <div className="flex flex-col items-end gap-1">
                    <button
                      type="button"
                      disabled={r.status === "accepted"}
                      onClick={() => {
                        const note = window.prompt("Optional staff note:");
                        void adminPatchConnectionRequest(r.id, { status: "accepted", admin_note: note || null }).then(
                          () => void load(),
                        );
                      }}
                      className="text-xs font-bold text-mint-600 hover:underline disabled:opacity-40"
                    >
                      Accept
                    </button>
                    <button
                      type="button"
                      disabled={r.status === "rejected"}
                      onClick={() => {
                        const note = window.prompt("Optional staff note:");
                        void adminPatchConnectionRequest(r.id, { status: "rejected", admin_note: note || null }).then(
                          () => void load(),
                        );
                      }}
                      className="text-xs font-bold text-rose-600 hover:underline disabled:opacity-40"
                    >
                      Reject
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {requests?.length === 0 && <p className="p-6 text-center font-medium text-ink-muted">No requests in this filter.</p>}
      </div>
    </AdminLayout>
  );
}
