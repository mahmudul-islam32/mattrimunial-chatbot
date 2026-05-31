"use client";

import { useEffect, useId, useState } from "react";
import { createPortal } from "react-dom";
import type { ChatMatchCard } from "@/lib/api";
import { MatchProfileAvatar } from "@/components/MatchProfileAvatar";
import {
  buildPersonalSection,
  buildPublicSections,
  buildTeaser,
  normalizeGender,
} from "@/lib/matchProfile";
import { useTranslation } from "@/i18n/LocaleProvider";

type Props = {
  card: ChatMatchCard;
  open: boolean;
  onClose: () => void;
};

export function MatchBiodataModal({ card, open, onClose }: Props) {
  const { t } = useTranslation();
  const [mounted, setMounted] = useState(false);
  const titleId = useId();
  const sections = buildPublicSections(card);
  const personalSection = buildPersonalSection(card);
  const teaser = buildTeaser(card);
  const gender = normalizeGender(card);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = prev;
      window.removeEventListener("keydown", onKey);
    };
  }, [open, onClose]);

  if (!open || !mounted) return null;

  return createPortal(
    <div
      className="fixed inset-0 z-[9999] flex items-end justify-center bg-[#3d3350]/50 p-3 backdrop-blur-[2px] sm:items-center sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      onClick={onClose}
    >
      <div
        className="flex w-full max-w-lg flex-col overflow-hidden rounded-3xl border border-lavender-100 bg-white shadow-2xl"
        style={{ maxHeight: "min(92vh, 720px)" }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="relative shrink-0 bg-gradient-to-br from-lavender-50 via-white to-blossom-50 px-5 pb-5 pt-5">
          <button
            type="button"
            onClick={onClose}
            className="absolute right-4 top-4 flex h-8 w-8 items-center justify-center rounded-full border border-lavender-100 bg-white text-lg leading-none text-ink-muted shadow-sm hover:text-ink"
            aria-label={t("common.close")}
          >
            ×
          </button>
          <div className="flex gap-4 pr-8">
            <MatchProfileAvatar card={card} size="lg" />
            <div className="min-w-0 flex-1 pt-1">
              <p className="text-xs font-bold uppercase tracking-wider text-lavender-600">
                {t("matchProfile.biodataTitle")}
              </p>
              <h2 id={titleId} className="font-display text-xl font-semibold text-ink">
                {t(teaser.genderKey)}
              </h2>
              {teaser.line1 && <p className="mt-1 text-sm font-medium text-ink">{teaser.line1}</p>}
              {teaser.line2 && <p className="mt-0.5 text-sm text-ink-muted">{teaser.line2}</p>}
              <span className="mt-2 inline-flex rounded-full bg-mint-100 px-2.5 py-0.5 text-xs font-bold text-mint-800">
                {t("matchCards.matchPct", { pct: Math.round(card.rag_score * 100) })}
              </span>
            </div>
          </div>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 py-4">
          {sections.length === 0 ? (
            <p className="rounded-2xl border border-lavender-100 bg-lavender-50/50 px-4 py-3 text-sm text-ink-muted">
              {t("matches.emptyValue")}
            </p>
          ) : (
            sections.map((section) => (
              <section key={section.id} className="mb-5 last:mb-0">
                <h3 className="border-b border-lavender-100 pb-1.5 font-display text-sm font-semibold text-lavender-800">
                  {t(section.titleKey)}
                </h3>
                <dl className="mt-3 grid gap-3 sm:grid-cols-2">
                  {section.fields.map((field) => (
                    <div
                      key={field.key}
                      className={field.key === "partner_preferences" ? "sm:col-span-2" : ""}
                    >
                      <dt className="text-[10px] font-bold uppercase tracking-wide text-ink-muted">
                        {t(field.labelKey)}
                      </dt>
                      <dd className="mt-0.5 text-sm font-medium leading-relaxed text-ink">{field.value}</dd>
                    </div>
                  ))}
                </dl>
              </section>
            ))
          )}

          {personalSection ? (
            <section className="mt-2 rounded-2xl border border-mint-200 bg-mint-50/60 p-4">
              <h3 className="font-display text-sm font-semibold text-mint-900">{t(personalSection.titleKey)}</h3>
              <dl className="mt-3 grid gap-3 sm:grid-cols-2">
                {personalSection.fields.map((field) => (
                  <div
                    key={field.key}
                    className={
                      field.key.includes("address") || field.key.includes("info") ? "sm:col-span-2" : ""
                    }
                  >
                    <dt className="text-[10px] font-bold uppercase tracking-wide text-mint-800/80">
                      {t(field.labelKey)}
                    </dt>
                    <dd className="mt-0.5 text-sm font-medium text-ink">{field.value}</dd>
                  </div>
                ))}
              </dl>
            </section>
          ) : (
            <p className="rounded-2xl border border-amber-100 bg-amber-50 px-4 py-3 text-sm leading-relaxed text-amber-950">
              {t("matchCards.personalLocked")}
            </p>
          )}
        </div>

        <div className="shrink-0 border-t border-lavender-100 bg-lavender-50/50 px-5 py-3 text-center text-xs text-ink-muted">
          {t("matchProfile.refId", { id: card.user_id })}
          {gender !== "unknown" && (
            <>
              <span className="mx-2" aria-hidden>
                ·
              </span>
              <span>{t(teaser.genderKey)}</span>
            </>
          )}
        </div>
      </div>
    </div>,
    document.body,
  );
}
