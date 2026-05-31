"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PageCard } from "@/components/PageCard";
import { useRedirectSignedInToChat } from "@/hooks/useRedirectSignedInToChat";
import { useTranslation } from "@/i18n/LocaleProvider";
import { loginUser } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const { t } = useTranslation();
  useRedirectSignedInToChat();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await loginUser(email, password);
      router.push("/chat");
    } catch (err) {
      setError(err instanceof Error ? err.message : t("auth.loginFailed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell narrow>
      <div className="flex min-h-[70vh] flex-col justify-center py-8">
        <PageCard title={t("auth.welcomeBack")} subtitle={t("auth.signInSubtitle")} emoji="🌷">
          <form className="space-y-4" onSubmit={onSubmit}>
            <div>
              <label className="text-sm font-bold text-ink">{t("common.email")}</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="input-field mt-1.5"
              />
            </div>
            <div>
              <label className="text-sm font-bold text-ink">{t("common.password")}</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input-field mt-1.5"
              />
            </div>
            {error && <p className="rounded-xl bg-rose-50 px-3 py-2 text-sm font-medium text-rose-700">{error}</p>}
            <button type="submit" disabled={loading} className="btn-primary w-full">
              {loading ? t("auth.signingIn") : t("auth.signIn")}
            </button>
          </form>
          <p className="mt-6 text-center text-sm text-ink-muted">
            {t("auth.newHere")}{" "}
            <Link href="/register" className="font-bold text-lavender-600 hover:underline">
              {t("auth.createAccount")}
            </Link>
          </p>
          <p className="mt-3 text-center text-sm">
            <Link href="/chat" className="font-semibold text-blossom-600 hover:underline">
              {t("auth.backToChat")}
            </Link>
          </p>
        </PageCard>
      </div>
    </AppShell>
  );
}
