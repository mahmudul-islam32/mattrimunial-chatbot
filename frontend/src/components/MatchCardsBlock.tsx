"use client";

import { useState } from "react";
import { MatchProfileCard } from "@/components/MatchProfileCard";
import { postConnectionRequest, type ChatMatchCard } from "@/lib/api";
import { useTranslation } from "@/i18n/LocaleProvider";

export function MatchCardsBlock({
  cards,
  chatToken,
}: {
  cards: ChatMatchCard[];
  chatToken: string;
}) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState<number | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [sent, setSent] = useState<Record<number, boolean>>({});
  const [notes, setNotes] = useState<Record<number, string>>({});

  const send = async (c: ChatMatchCard) => {
    setBusy(c.user_id);
    setErr(null);
    try {
      const n = (notes[c.user_id] || "").trim();
      await postConnectionRequest(chatToken, c.user_id, n || undefined);
      setSent((prev) => ({ ...prev, [c.user_id]: true }));
    } catch (e) {
      setErr(e instanceof Error ? e.message : t("matchCards.requestFailed"));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="mt-4 space-y-3">
      <p className="text-xs font-bold uppercase tracking-wider text-lavender-600">{t("matchCards.title")}</p>
      {err && <p className="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{err}</p>}
      <div className="grid gap-3 sm:grid-cols-2">
        {cards.map((c) => (
          <MatchProfileCard key={c.user_id} card={c} compact>
            <label className="mt-3 block text-xs font-semibold text-ink-muted">
              {t("matchCards.noteLabel")}
              <input
                type="text"
                value={notes[c.user_id] ?? ""}
                disabled={sent[c.user_id]}
                onChange={(e) => setNotes((prev) => ({ ...prev, [c.user_id]: e.target.value }))}
                className="input-field mt-1 !py-2 !text-xs"
              />
            </label>
            <button
              type="button"
              disabled={busy === c.user_id || sent[c.user_id]}
              onClick={() => void send(c)}
              className="btn-primary mt-3 w-full !py-2 !text-xs"
            >
              {sent[c.user_id]
                ? t("matchCards.requestSent")
                : busy === c.user_id
                  ? t("matchCards.sending")
                  : t("matchCards.requestIntro")}
            </button>
          </MatchProfileCard>
        ))}
      </div>
    </div>
  );
}
