"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { MatchProfileCard } from "@/components/MatchProfileCard";
import { useRedirectSignedInToChat } from "@/hooks/useRedirectSignedInToChat";
import { useTranslation } from "@/i18n/LocaleProvider";
import { fetchAuthMe, fetchMatches, getToken, type ChatMatchCard } from "@/lib/api";

export default function MatchesPage() {
  const router = useRouter();
  const { t } = useTranslation();
  useRedirectSignedInToChat();
  const [matches, setMatches] = useState<ChatMatchCard[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [verified, setVerified] = useState(false);

  const load = useCallback(async () => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [me, data] = await Promise.all([fetchAuthMe(), fetchMatches()]);
      setVerified(me.is_verified);
      setMatches(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : t("matches.loadFailed"));
      setMatches(null);
    } finally {
      setLoading(false);
    }
  }, [router, t]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <AppShell>
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="page-title">{t("matches.title")}</h1>
          <p className="page-subtitle">{t("matches.subtitle")}</p>
          {!loading && (
            <p className="mt-3">
              {verified ? (
                <span className="inline-flex rounded-full bg-mint-100 px-3 py-1 text-xs font-bold text-mint-700">
                  {t("matches.verified")}
                </span>
              ) : (
                <span className="inline-flex rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-800">
                  {t("matches.pendingVerification")}
                </span>
              )}
            </p>
          )}
        </div>
        <div className="flex gap-2">
          <Link href="/onboarding" className="btn-secondary">
            {t("matches.onboarding")}
          </Link>
          <button type="button" onClick={() => void load()} className="btn-secondary">
            {t("common.refresh")}
          </button>
        </div>
      </div>

      {loading && <p className="font-semibold text-ink-muted">{t("matches.loading")}</p>}
      {error && (
        <p className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm font-medium text-rose-700">
          {error}
        </p>
      )}

      {matches && matches.length === 0 && !error && (
        <div className="glass-card p-8 text-center">
          <p className="text-4xl" aria-hidden>
            🔍
          </p>
          <p className="mt-4 text-sm text-ink-muted">{t("matches.empty")}</p>
        </div>
      )}

      {matches && matches.length > 0 && (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {matches.map((m) => (
            <MatchProfileCard key={m.user_id} card={m} />
          ))}
        </div>
      )}
    </AppShell>
  );
}
