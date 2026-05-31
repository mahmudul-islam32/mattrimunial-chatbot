"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { AdminLayout } from "@/components/admin/AdminLayout";
import { BiodataEditor } from "@/components/admin/BiodataEditor";
import { useAdminGuard } from "@/hooks/useAdminGuard";
import {
  adminDeleteEmailUser,
  adminGetEmailUser,
  adminPatchEmailUser,
  adminSetEmailUserVerified,
} from "@/lib/api";

export default function AdminEmailUserDetailPage() {
  const ready = useAdminGuard();
  const params = useParams();
  const router = useRouter();
  const emailUserId = Number(params.id);
  const [user, setUser] = useState<Awaited<ReturnType<typeof adminGetEmailUser>> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [busy, setBusy] = useState(false);
  const [fields, setFields] = useState({
    gender: "",
    religion: "",
    district: "",
    education: "",
    occupation: "",
    age_or_dob: "",
    bio_raw_text: "",
  });

  const load = useCallback(async () => {
    if (!Number.isFinite(emailUserId)) return;
    try {
      const u = await adminGetEmailUser(emailUserId);
      setUser(u);
      setFields({
        gender: u.gender ?? "",
        religion: u.religion ?? "",
        district: u.district ?? "",
        education: u.education ?? "",
        occupation: u.occupation ?? "",
        age_or_dob: u.age_or_dob ?? "",
        bio_raw_text: u.bio_raw_text ?? "",
      });
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    }
  }, [emailUserId]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  const saveProfile = async () => {
    setSaving(true);
    setStatus(null);
    try {
      setUser(await adminPatchEmailUser(emailUserId, { ...fields, reindex_rag: true }));
      setStatus("Profile saved.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  const saveBiodata = async (answers: Record<string, string>) => {
    setSaving(true);
    try {
      setUser(await adminPatchEmailUser(emailUserId, { answers, reindex_rag: true }));
      setStatus("Biodata updated.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  const toggleVerify = async () => {
    if (!user) return;
    setBusy(true);
    try {
      await adminSetEmailUserVerified(emailUserId, !user.is_verified);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed");
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!user || !window.confirm(`Delete ${user.email}?`)) return;
    try {
      await adminDeleteEmailUser(emailUserId);
      router.push("/admin/users");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed");
    }
  };

  if (!ready) {
    return <div className="flex min-h-screen items-center justify-center text-ink-muted">Loading…</div>;
  }

  if (!Number.isFinite(emailUserId)) {
    return (
      <AdminLayout>
        <p className="p-8 text-center text-ink-muted">Invalid user</p>
      </AdminLayout>
    );
  }

  return (
    <AdminLayout>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <Link href="/admin/users" className="text-sm font-bold text-lavender-600 hover:underline">
          ← Users
        </Link>
        <button type="button" onClick={() => void remove()} className="text-sm font-bold text-rose-600 hover:underline">
          Delete user
        </button>
      </div>

      {error && <p className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
      {status && <p className="mb-4 rounded-2xl border border-mint-200 bg-mint-50 p-3 text-sm text-mint-800">{status}</p>}

      {user && (
        <div className="space-y-8">
          <section className="glass-card p-6">
            <h1 className="page-title">{user.email}</h1>
            <p className="page-subtitle">
              Email user #{user.id} · {user.session_count} chat session(s) · {user.answered_count}/{user.question_total}{" "}
              biodata fields
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              {user.is_verified ? (
                <span className="rounded-full bg-mint-100 px-3 py-1 text-xs font-bold text-mint-700">Verified</span>
              ) : (
                <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-800">Not verified</span>
              )}
              {user.auth_user_id && (
                <span className="rounded-full bg-sky-100 px-3 py-1 text-xs font-bold text-sky-800">
                  Registered account #{user.auth_user_id}
                </span>
              )}
              {user.save_data_opt_in === true && (
                <span className="rounded-full bg-lavender-100 px-3 py-1 text-xs font-bold text-lavender-800">Saves biodata</span>
              )}
            </div>
            <button type="button" disabled={busy} onClick={() => void toggleVerify()} className="btn-primary mt-4 !py-2">
              {user.is_verified ? "Revoke verification" : "Mark verified"}
            </button>
          </section>

          <section className="glass-card p-6">
            <h2 className="font-display text-lg font-semibold text-ink">Structured fields</h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              {(
                [
                  ["gender", "Gender"],
                  ["religion", "Religion"],
                  ["district", "District"],
                  ["education", "Education"],
                  ["occupation", "Occupation"],
                  ["age_or_dob", "Age / DOB"],
                ] as const
              ).map(([key, label]) => (
                <label key={key} className="text-sm">
                  <span className="font-bold text-ink">{label}</span>
                  <input
                    value={fields[key]}
                    onChange={(e) => setFields((f) => ({ ...f, [key]: e.target.value }))}
                    className="input-field mt-1.5"
                  />
                </label>
              ))}
            </div>
            <label className="mt-4 block text-sm">
              <span className="font-bold text-ink">Biodata text (search index)</span>
              <textarea
                rows={6}
                value={fields.bio_raw_text}
                onChange={(e) => setFields((f) => ({ ...f, bio_raw_text: e.target.value }))}
                className="input-field mt-1.5 resize-y font-mono !text-xs"
              />
            </label>
            <button type="button" disabled={saving} onClick={() => void saveProfile()} className="btn-primary mt-4">
              Save profile
            </button>
          </section>

          {user.answers_display.length > 0 && (
            <section>
              <h2 className="mb-4 font-display text-lg font-semibold text-ink">Chat biodata</h2>
              <BiodataEditor rows={user.answers_display} saving={saving} onSave={saveBiodata} />
            </section>
          )}
        </div>
      )}
    </AdminLayout>
  );
}
