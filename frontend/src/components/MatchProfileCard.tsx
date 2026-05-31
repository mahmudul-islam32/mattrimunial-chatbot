"use client";

import { useState } from "react";
import type { ChatMatchCard } from "@/lib/api";
import { MatchBiodataModal } from "@/components/MatchBiodataModal";
import { MatchProfileAvatar } from "@/components/MatchProfileAvatar";
import { buildTeaser } from "@/lib/matchProfile";
import { useTranslation } from "@/i18n/LocaleProvider";

type Props = {
  card: ChatMatchCard;
  children?: React.ReactNode;
  compact?: boolean;
};

export function MatchProfileCard({ card, children, compact = false }: Props) {
  const { t } = useTranslation();
  const [modalOpen, setModalOpen] = useState(false);
  const teaser = buildTeaser(card);

  return (
    <>
      <article
        className={`overflow-hidden rounded-2xl border border-lavender-100 bg-gradient-to-br from-white to-lavender-50/40 shadow-bubble ${
          compact ? "p-3" : "p-4"
        }`}
      >
        <div className="flex gap-3">
          <MatchProfileAvatar card={card} size={compact ? "sm" : "md"} />
          <div className="min-w-0 flex-1">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="font-display text-sm font-semibold text-ink">{t(teaser.genderKey)}</p>
                <p className="text-[10px] font-bold uppercase tracking-wide text-ink-muted">
                  {t("matchProfile.biodataTitle")}
                </p>
              </div>
              <span className="shrink-0 rounded-full bg-mint-100 px-2 py-0.5 text-[10px] font-bold text-mint-800">
                {t("matchCards.matchPct", { pct: Math.round(card.rag_score * 100) })}
              </span>
            </div>
            {teaser.line1 && (
              <p className="mt-2 text-xs font-medium leading-relaxed text-ink">{teaser.line1}</p>
            )}
            {teaser.line2 && <p className="mt-0.5 text-xs text-ink-muted">{teaser.line2}</p>}
            {teaser.line3 && !compact && (
              <p className="mt-0.5 text-xs text-ink-muted/90">{teaser.line3}</p>
            )}
          </div>
        </div>

        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="btn-secondary mt-3 w-full !py-2 !text-xs"
        >
          {t("matchProfile.showDetails")}
        </button>

        {children}
      </article>

      <MatchBiodataModal card={card} open={modalOpen} onClose={() => setModalOpen(false)} />
    </>
  );
}
