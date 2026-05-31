"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { AdminLayout } from "@/components/admin/AdminLayout";
import { BiodataEditor } from "@/components/admin/BiodataEditor";
import { useAdminGuard } from "@/hooks/useAdminGuard";
import {
  adminDeleteChatSession,
  adminGetChatSession,
  adminPatchChatSession,
  adminSyncChatSessionToProfile,
} from "@/lib/api";

export default function AdminChatSessionPage() {
  const ready = useAdminGuard();
  const router = useRouter();
  const params = useParams();
  const sessionId = Number(params.sessionId);
  const [data, setData] = useState<Awaited<ReturnType<typeof adminGetChatSession>> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [linkUserId, setLinkUserId] = useState("");

  const load = useCallback(async () => {
    if (!Number.isFinite(sessionId)) return;
    try {
      const d = await adminGetChatSession(sessionId);
      setData(d);
      setLinkUserId(d.email_user_id ? String(d.email_user_id) : d.user_id ? String(d.user_id) : "");
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
      setData(null);
    }
  }, [sessionId]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  const saveBiodata = async (answers: Record<string, string>, contactEmail?: string) => {
    setSaving(true);
    setStatus(null);
    try {
      await adminPatchChatSession(sessionId, {
        answers,
        contact_email: contactEmail,
        user_id: linkUserId ? Number(linkUserId) : undefined,
      });
      setStatus("Biodata saved.");
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  const syncProfile = async () => {
    setSaving(true);
    setStatus(null);
    try {
      const uid = linkUserId ? Number(linkUserId) : undefined;
      const res = await adminSyncChatSessionToProfile(sessionId, uid);
      setStatus(`Synced to user profile #${res.synced_user_id}.`);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Sync failed");
    } finally {
      setSaving(false);
    }
  };

  const removeSession = async () => {
    if (!window.confirm(`Delete chat session #${sessionId}? This cannot be undone.`)) return;
    try {
      await adminDeleteChatSession(sessionId);
      router.push("/admin/chat");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed");
    }
  };

  if (!ready) {
    return <div className="flex min-h-screen items-center justify-center text-ink-muted">Loading…</div>;
  }

  return (
    <AdminLayout>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <Link href="/admin/chat" className="text-sm font-bold text-lavender-600 hover:underline">
          ← Chat sessions
        </Link>
        <button type="button" onClick={() => void removeSession()} className="text-sm font-bold text-rose-600 hover:underline">
          Delete session
        </button>
      </div>

      {error && (
        <p className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">{error}</p>
      )}
      {status && (
        <p className="mb-4 rounded-2xl border border-mint-200 bg-mint-50 p-3 text-sm font-medium text-mint-800">{status}</p>
      )}

      {data && (
        <div className="space-y-8">
          <header className="glass-card p-6">
            <h1 className="page-title">Session #{data.session_id}</h1>
            <div className="mt-3 flex flex-wrap gap-2 text-xs font-bold">
              <span className="rounded-full bg-lavender-100 px-3 py-1 text-lavender-800">
                {data.completed ? "Completed" : "In progress"}
              </span>
              <span className="rounded-full bg-sky-100 px-3 py-1 text-sky-800">
                Save biodata: {data.save_data_opt_in === null ? "pending" : data.save_data_opt_in ? "yes" : "no"}
              </span>
              {data.email_user_id && (
                <Link href={`/admin/users/${data.email_user_id}`} className="rounded-full bg-blossom-100 px-3 py-1 text-blossom-800 hover:underline">
                  Email user #{data.email_user_id}
                </Link>
              )}
            </div>
            <div className="mt-4 flex flex-wrap items-end gap-3">
              <label className="text-sm">
                <span className="font-bold text-ink">Link to user ID</span>
                <input
                  type="number"
                  value={linkUserId}
                  onChange={(e) => setLinkUserId(e.target.value)}
                  className="input-field mt-1.5 w-40"
                  placeholder="User id"
                />
              </label>
              <button type="button" disabled={saving} onClick={() => void syncProfile()} className="btn-primary !py-2">
                Sync to user profile
              </button>
            </div>
          </header>

          <section>
            <h2 className="mb-4 font-display text-lg font-semibold text-ink">Editable biodata</h2>
            <BiodataEditor
              rows={data.answers_display}
              contactEmail={data.contact_email}
              saving={saving}
              onSave={saveBiodata}
            />
          </section>

          <section className="space-y-3">
            <h2 className="font-display text-lg font-semibold text-ink">Chat transcript</h2>
            {data.messages.map((m) => (
              <div
                key={m.id}
                className={`rounded-2xl border px-4 py-3 text-sm shadow-bubble ${
                  m.role === "user" ? "border-blossom-200 bg-blossom-50/50" : "border-lavender-100 bg-white"
                }`}
              >
                <p className="text-xs font-bold uppercase text-ink-muted">{m.role}</p>
                <p className="mt-1 whitespace-pre-wrap text-ink">{m.content}</p>
              </div>
            ))}
          </section>
        </div>
      )}
    </AdminLayout>
  );
}
