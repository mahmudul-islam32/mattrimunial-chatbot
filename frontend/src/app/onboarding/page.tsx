"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { useRedirectSignedInToChat } from "@/hooks/useRedirectSignedInToChat";
import { useTranslation } from "@/i18n/LocaleProvider";
import { clearToken, fetchAuthMe, fetchProfileMe, getToken, submitAnswers, uploadBiodata } from "@/lib/api";

export default function OnboardingPage() {
  const router = useRouter();
  const { t, messages } = useTranslation();
  useRedirectSignedInToChat();
  const [status, setStatus] = useState<string | null>(null);
  const [missing, setMissing] = useState<string[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(true);
  const [verified, setVerified] = useState(false);

  const fieldLabels = useMemo(
    () => ({
      gender: t("onboarding.fields.gender"),
      religion: t("onboarding.fields.religion"),
      district: t("onboarding.fields.district"),
      education: t("onboarding.fields.education"),
      occupation: t("onboarding.fields.occupation"),
      age_or_dob: t("onboarding.fields.age_or_dob"),
    }),
    [t],
  );

  const refresh = useCallback(async () => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setLoading(true);
    try {
      const [me, data] = await Promise.all([fetchAuthMe(), fetchProfileMe()]);
      setVerified(me.is_verified);
      setMissing(data.missing_fields);
      setStep(data.onboarding_step);
      setStatus(null);
    } catch {
      router.replace("/login");
    } finally {
      setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const missingFieldsForm = useMemo(
    () =>
      missing.map((key) => (
        <div key={key}>
          <label className="text-sm font-bold text-ink">
            {fieldLabels[key as keyof typeof fieldLabels] ?? key}
          </label>
          <input
            value={answers[key] ?? ""}
            onChange={(e) => setAnswers((a) => ({ ...a, [key]: e.target.value }))}
            className="input-field mt-1.5"
          />
        </div>
      )),
    [missing, answers, fieldLabels],
  );

  async function onUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setStatus(t("onboarding.uploading"));
    try {
      const res = await uploadBiodata(file);
      setMissing(res.missing_fields);
      setStep(res.onboarding_step);
      setStatus(t("onboarding.indexed", { chars: res.chars_extracted }));
    } catch (err) {
      setStatus(err instanceof Error ? err.message : t("onboarding.uploadFailed"));
    }
  }

  async function onSaveAnswers(e: React.FormEvent) {
    e.preventDefault();
    setStatus(t("onboarding.saving"));
    try {
      const res = await submitAnswers(answers);
      setMissing(res.missing_fields);
      if (res.ready_for_matching) {
        setStep(3);
        setStatus(t("onboarding.ready"));
      } else {
        setStatus(t("onboarding.savedRemaining"));
      }
    } catch (err) {
      setStatus(err instanceof Error ? err.message : t("onboarding.saveFailed"));
    }
  }

  if (loading) {
    return (
      <AppShell>
        <div className="flex min-h-[50vh] items-center justify-center">
          <p className="font-semibold text-ink-muted">{t("onboarding.loading")}</p>
        </div>
      </AppShell>
    );
  }

  const stepLabels: readonly string[] = messages.onboarding.steps;

  return (
    <AppShell>
      <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="page-title">{t("onboarding.title")}</h1>
          <p className="page-subtitle">{t("onboarding.subtitle")}</p>
          <div className="mt-3">
            {verified ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-mint-100 px-3 py-1 text-xs font-bold text-mint-700">
                {t("onboarding.verified")}
              </span>
            ) : (
              <span className="inline-flex rounded-full bg-lavender-100 px-3 py-1 text-xs font-bold text-lavender-700">
                {t("onboarding.verificationPending")}
              </span>
            )}
          </div>
        </div>
        <button
          type="button"
          onClick={() => {
            clearToken();
            router.push("/login");
          }}
          className="text-sm font-bold text-ink-muted hover:text-ink"
        >
          {t("onboarding.logOut")}
        </button>
      </div>

      <ol className="mb-8 flex flex-wrap gap-2 text-sm font-bold">
        {stepLabels.map((label, idx) => (
          <li
            key={label}
            className={`rounded-full px-4 py-2 transition ${
              step >= idx + 1
                ? "bg-gradient-to-r from-blossom-400 to-lavender-400 text-white shadow-bubble"
                : "bg-white/80 text-ink-muted ring-1 ring-lavender-100"
            }`}
          >
            {idx + 1}. {label}
          </li>
        ))}
      </ol>

      <section className="glass-card space-y-6 p-8">
        <div>
          <h2 className="font-display text-lg font-semibold text-ink">{t("onboarding.uploadTitle")}</h2>
          <p className="mt-1 text-sm text-ink-muted">{t("onboarding.uploadHint")}</p>
          <input
            type="file"
            accept=".txt,.pdf"
            onChange={(e) => void onUpload(e)}
            className="mt-4 block w-full text-sm text-ink-muted file:mr-4 file:cursor-pointer file:rounded-2xl file:border-0 file:bg-lavender-100 file:px-4 file:py-2.5 file:text-sm file:font-bold file:text-lavender-700 hover:file:bg-lavender-200"
          />
        </div>

        {missing.length > 0 && (
          <form className="space-y-4 border-t border-lavender-100 pt-6" onSubmit={onSaveAnswers}>
            <h2 className="font-display text-lg font-semibold text-ink">{t("onboarding.moreDetails")}</h2>
            <p className="text-sm text-ink-muted">{t("onboarding.moreDetailsHint")}</p>
            {missingFieldsForm}
            <button type="submit" className="btn-primary">
              {t("onboarding.saveAnswers")}
            </button>
          </form>
        )}

        {status && (
          <p className="rounded-2xl bg-sky-50 px-4 py-3 text-sm font-medium text-sky-800">{status}</p>
        )}

        <div className="flex flex-wrap gap-3 border-t border-lavender-100 pt-6">
          <Link href="/matches" className="btn-primary">
            {t("onboarding.viewMatches")}
          </Link>
          <button type="button" onClick={() => void refresh()} className="btn-secondary">
            {t("onboarding.refreshStatus")}
          </button>
        </div>
      </section>
    </AppShell>
  );
}
