"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PageCard } from "@/components/PageCard";
import { useTranslation } from "@/i18n/LocaleProvider";
import { fetchAuthMe, loginUser } from "@/lib/api";

export default function AdminLoginPage() {
  const router = useRouter();
  const { t } = useTranslation();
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
      const me = await fetchAuthMe();
      if (!me.is_admin) {
        setError(t("admin.notAdmin"));
        localStorage.removeItem("access_token");
        return;
      }
      router.push("/admin");
    } catch {
      setError(t("auth.invalidCredentials"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell narrow hideNav>
      <div className="flex min-h-screen flex-col justify-center py-8">
        <PageCard title={t("admin.loginTitle")} subtitle={t("admin.loginSubtitle")} emoji="🔐">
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
            <button type="submit" disabled={loading} className="btn-primary w-full !from-lavender-500 !to-lavender-600">
              {loading ? t("auth.signingIn") : t("admin.signInAdmin")}
            </button>
          </form>
          <p className="mt-6 text-center text-sm">
            <Link href="/chat" className="font-bold text-lavender-600 hover:underline">
              {t("admin.backToSite")}
            </Link>
          </p>
        </PageCard>
      </div>
    </AppShell>
  );
}
