"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { MatchCardsBlock } from "@/components/MatchCardsBlock";
import { useTranslation } from "@/i18n/LocaleProvider";
import {
  clearChatCredentials,
  clearToken,
  createChatSession,
  fetchChatSession,
  getChatToken,
  getLocale,
  getToken,
  postChatMessage,
  setChatCredentials,
  type ChatMessage,
} from "@/lib/api";

function BotAvatar() {
  return (
    <div
      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-lavender-200 to-sky-200 text-lg shadow-bubble"
      aria-hidden
    >
      🌸
    </div>
  );
}

function UserAvatar({ label }: { label: string }) {
  return (
    <div
      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blossom-300 to-blossom-400 text-xs font-bold text-white shadow-bubble"
      aria-hidden
    >
      {label.slice(0, 1).toUpperCase()}
    </div>
  );
}

function TypingIndicator() {
  return (
    <div className="flex items-end gap-2">
      <BotAvatar />
      <div className="flex items-center gap-1.5 rounded-2xl rounded-bl-md border border-lavender-100 bg-white px-4 py-3 shadow-bubble">
        <span className="typing-dot h-2 w-2 rounded-full bg-lavender-400" />
        <span className="typing-dot h-2 w-2 rounded-full bg-lavender-400" />
        <span className="typing-dot h-2 w-2 rounded-full bg-lavender-400" />
      </div>
    </div>
  );
}

function MessageRow({
  message: m,
  chatToken,
  youLabel,
  assistantLabel,
}: {
  message: ChatMessage;
  chatToken: string | null;
  youLabel: string;
  assistantLabel: string;
}) {
  const isUser = m.role === "user";

  return (
    <div className={`flex gap-2.5 ${isUser ? "flex-row-reverse" : "flex-row"}`}>
      {isUser ? <UserAvatar label={youLabel} /> : <BotAvatar />}
      <div className={`max-w-[min(100%,28rem)] sm:max-w-[75%] ${isUser ? "items-end" : "items-start"} flex flex-col`}>
        <div
          className={`rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-bubble ${
            isUser
              ? "rounded-br-md bg-gradient-to-br from-blossom-400 to-blossom-500 font-medium text-white"
              : "rounded-bl-md border border-lavender-100/80 bg-white text-ink"
          }`}
        >
          <p className="whitespace-pre-wrap">{m.content}</p>
          {m.meta?.type === "matches" && m.meta.cards && chatToken && (
            <div className="mt-3 overflow-visible">
              <MatchCardsBlock cards={m.meta.cards} chatToken={chatToken} />
            </div>
          )}
        </div>
        <span
          className={`mt-1 px-1 text-[10px] font-semibold uppercase tracking-wide text-ink-muted/70 ${isUser ? "text-right" : ""}`}
        >
          {isUser ? youLabel : assistantLabel}
        </span>
      </div>
    </div>
  );
}

export default function ChatPage() {
  const { t, locale } = useTranslation();
  const [isSignedIn, setIsSignedIn] = useState(false);
  const [started, setStarted] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [chatToken, setChatTokenState] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);
  const [progress, setProgress] = useState<{ step: number; total: number } | null>(null);
  const [contactEmail, setContactEmail] = useState<string | null>(null);
  const [saveConsent, setSaveConsent] = useState<boolean | null>(null);
  const [isVerified, setIsVerified] = useState(false);
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const prevLocale = useRef(locale);

  const scrollToBottom = () => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const resetSessionState = () => {
    clearChatCredentials();
    setStarted(false);
    setChatTokenState(null);
    setMessages([]);
    setCompleted(false);
    setContactEmail(null);
    setSaveConsent(null);
    setIsVerified(false);
    setProgress(null);
  };

  const initSession = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const preferredLocale = getLocale();
      const existing = getChatToken();
      if (existing) {
        try {
          const cur = await fetchChatSession(existing);
          if (cur.locale && cur.locale !== preferredLocale) {
            clearChatCredentials();
          } else {
            setChatTokenState(existing);
            setMessages(cur.messages);
            setCompleted(cur.completed);
            setContactEmail(cur.contact_email);
            setSaveConsent(cur.save_data_opt_in);
            setIsVerified(cur.is_verified);
            if (cur.question_total) {
              setProgress({ step: cur.prereq_step, total: cur.question_total });
            }
            setLoading(false);
            return;
          }
        } catch {
          clearChatCredentials();
        }
      }
      const created = await createChatSession();
      setChatCredentials(created.chat_token, created.session_id);
      setChatTokenState(created.chat_token);
      setMessages(created.messages);
      setCompleted(false);
      const cur = await fetchChatSession(created.chat_token);
      setContactEmail(cur.contact_email);
      setSaveConsent(cur.save_data_opt_in);
      setIsVerified(cur.is_verified);
      setProgress({ step: cur.prereq_step, total: cur.question_total });
    } catch (e) {
      setError(e instanceof Error ? e.message : t("chat.couldNotStart"));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading, sending]);

  useEffect(() => {
    const signedIn = !!getToken();
    setIsSignedIn(signedIn);
    if (signedIn) {
      setStarted(true);
      void initSession();
    }
  }, [initSession]);

  useEffect(() => {
    if (started && !loading && chatToken) {
      inputRef.current?.focus();
    }
  }, [started, loading, chatToken]);

  useEffect(() => {
    if (prevLocale.current !== locale) {
      const wasActive = started || !!chatToken;
      resetSessionState();
      if (wasActive) {
        setStarted(true);
        void initSession();
      }
    }
    prevLocale.current = locale;
  }, [locale, started, chatToken, initSession]);

  const onSend = async () => {
    const tok = chatToken;
    const text = input.trim();
    if (!tok || !text || sending) return;
    setSending(true);
    setError(null);
    setInput("");
    try {
      const { messages: newOnes } = await postChatMessage(tok, text);
      setMessages((prev) => {
        const ids = new Set(prev.map((m) => m.id));
        const merged = [...prev];
        for (const m of newOnes) {
          if (!ids.has(m.id)) merged.push(m);
        }
        return merged;
      });
      const cur = await fetchChatSession(tok);
      setContactEmail(cur.contact_email);
      setSaveConsent(cur.save_data_opt_in);
      setIsVerified(cur.is_verified);
      setProgress({ step: cur.prereq_step, total: cur.question_total });
    } catch (e) {
      setError(e instanceof Error ? e.message : t("chat.sendFailed"));
    } finally {
      setSending(false);
    }
  };

  const startFresh = () => {
    resetSessionState();
  };

  const answeredCount = useMemo(() => {
    const userCount = messages.filter((m) => m.role === "user").length;
    return progress ? Math.min(userCount, progress.total) : userCount;
  }, [messages, progress]);

  const progressPct = progress && progress.total > 0 ? Math.round((answeredCount / progress.total) * 100) : 0;

  const signOut = () => {
    clearToken();
    window.location.href = "/login";
  };

  return (
    <div className="flex min-h-screen flex-col">
      {!isSignedIn && (
        <header className="sticky top-0 z-20 border-b border-white/70 bg-white/75 px-4 py-3 backdrop-blur-lg">
          <div className="mx-auto flex max-w-3xl items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <span
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-blossom-200 via-lavender-200 to-sky-200 text-xl shadow-bubble"
                aria-hidden
              >
                💕
              </span>
              <div className="min-w-0">
                <h1 className="truncate font-display text-lg font-semibold text-ink">{t("chat.assistant")}</h1>
                <p className="truncate text-xs font-medium text-ink-muted">{t("chat.subtitle")}</p>
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              <LanguageSwitcher compact />
              <button type="button" onClick={() => startFresh()} className="btn-secondary !px-3 !py-2 !text-xs">
                {t("chat.newChat")}
              </button>
            </div>
          </div>

          {started && progress && (
            <div className="mx-auto mt-3 max-w-3xl">
              <div className="flex items-center justify-between text-xs font-bold text-ink-muted">
                <span>{t("chat.progress")}</span>
              </div>
              <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-lavender-100">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-blossom-400 via-lavender-400 to-sky-400 transition-all duration-500"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>
          )}
        </header>
      )}

      {isSignedIn && (
        <div className="fixed right-4 top-4 z-30 flex items-center gap-2">
          <LanguageSwitcher compact />
          <button
            type="button"
            onClick={signOut}
            className="rounded-full border border-lavender-100 bg-white/90 px-3 py-1.5 text-xs font-bold text-ink-muted shadow-bubble backdrop-blur hover:text-ink"
            aria-label={t("nav.signOut")}
          >
            {t("nav.signOut")}
          </button>
        </div>
      )}

      {!isSignedIn && started && (
        <div className="mx-auto flex max-w-3xl flex-wrap gap-2 px-4 pt-3">
          <span className="rounded-full border border-lavender-100 bg-white/90 px-3 py-1 text-xs font-semibold text-ink-muted shadow-sm">
            📧 {contactEmail ?? t("chat.emailPending")}
          </span>
          <span className="rounded-full border border-lavender-100 bg-white/90 px-3 py-1 text-xs font-semibold text-ink-muted shadow-sm">
            {saveConsent === null
              ? `💾 ${t("chat.saveChoicePending")}`
              : saveConsent
                ? `💾 ${t("chat.savingBiodata")}`
                : `🔒 ${t("chat.chatOnly")}`}
          </span>
          {isVerified && contactEmail && (
            <span className="rounded-full bg-mint-100 px-3 py-1 text-xs font-bold text-mint-700">
              ✓ {t("chat.verifiedProfile")}
            </span>
          )}
          {completed && (
            <span className="rounded-full bg-mint-100 px-3 py-1 text-xs font-bold text-mint-700">
              ✓ {t("chat.profileComplete")}
            </span>
          )}
        </div>
      )}

      {error && (
        <p
          className={`mx-auto rounded-2xl border border-rose-200 bg-rose-50 px-4 py-2 text-center text-sm font-medium text-rose-700 ${
            isSignedIn ? "fixed left-4 right-4 top-4 z-30 max-w-3xl" : "mt-3 max-w-3xl"
          }`}
        >
          {error}
        </p>
      )}

      <div className={`mx-auto flex w-full max-w-3xl flex-1 flex-col px-4 pb-32 ${isSignedIn ? "min-h-screen pt-4" : "pt-4"}`}>
        <section
          className={`glass-card flex flex-1 flex-col overflow-hidden !rounded-4xl !p-0 ${
            isSignedIn ? "min-h-[calc(100vh-6rem)]" : "min-h-[calc(100vh-14rem)]"
          }`}
        >
          {!started ? (
            <div className="flex flex-1 flex-col items-center justify-center p-8 text-center">
              <div className="animate-float text-6xl" aria-hidden>
                💬
              </div>
              <p className="mt-6 text-xs font-bold uppercase tracking-[0.2em] text-lavender-500">{t("chat.welcome")}</p>
              <h2 className="mt-2 font-display text-3xl font-semibold text-ink">{t("chat.heroTitle")}</h2>
              <p className="mt-4 max-w-sm text-sm leading-relaxed text-ink-muted">{t("chat.heroBody")}</p>
              <ul className="mt-6 space-y-2 text-left text-sm font-medium text-ink-muted">
                <li className="flex items-center gap-2">
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-blossom-100 text-xs">1</span>
                  {t("chat.step1")}
                </li>
                <li className="flex items-center gap-2">
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-lavender-100 text-xs">2</span>
                  {t("chat.step2")}
                </li>
                <li className="flex items-center gap-2">
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-sky-100 text-xs">3</span>
                  {t("chat.step3")}
                </li>
              </ul>
              <button
                type="button"
                onClick={() => {
                  setStarted(true);
                  void initSession();
                }}
                className="btn-primary mt-8 !px-8 !py-3.5 !text-base"
              >
                {t("chat.startChatting")}
              </button>
              <p className="mt-6 text-xs text-ink-muted">
                {t("chat.alreadyHaveAccount")}{" "}
                <Link href="/login" className="font-bold text-lavender-600 hover:underline">
                  {t("auth.signIn")}
                </Link>
              </p>
            </div>
          ) : isSignedIn && loading && messages.length === 0 ? (
            <div className="flex flex-1 flex-col items-center justify-center gap-4 p-8">
              <TypingIndicator />
            </div>
          ) : loading ? (
            <div className="flex flex-1 flex-col items-center justify-center gap-4 p-8">
              <TypingIndicator />
              <p className="text-sm font-semibold text-ink-muted">{t("chat.warmingUp")}</p>
            </div>
          ) : (
            <div className="flex flex-1 flex-col overflow-y-auto p-4 sm:p-5">
              <div className="flex flex-1 flex-col gap-5">
                {messages.length === 0 && (
                  <p className="py-8 text-center text-sm text-ink-muted">{t("chat.sayHello")}</p>
                )}
                {messages.map((m) => (
                  <MessageRow
                    key={m.id}
                    message={m}
                    chatToken={chatToken}
                    youLabel={t("common.you")}
                    assistantLabel={t("chat.assistantLabel")}
                  />
                ))}
                {sending && <TypingIndicator />}
                <div ref={bottomRef} />
              </div>
            </div>
          )}
        </section>
      </div>

      <div className="fixed bottom-0 left-0 right-0 border-t border-white/80 bg-white/85 px-4 py-4 backdrop-blur-xl">
        <div className="mx-auto flex max-w-3xl items-center gap-2">
          <input
            ref={inputRef}
            type="text"
            value={input}
            disabled={!started || loading || !chatToken}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void onSend();
              }
            }}
            placeholder={
              !started
                ? t("chat.placeholderStart")
                : completed
                  ? t("chat.placeholderFollowUp")
                  : t("chat.placeholderAnswer")
            }
            className="input-field min-w-0 flex-1 !rounded-full !border-lavender-100 !py-3.5 !pl-5 !pr-4 shadow-bubble disabled:bg-lavender-50/50"
          />
          <button
            type="button"
            disabled={!started || loading || sending || !chatToken || !input.trim()}
            onClick={() => void onSend()}
            aria-label={t("chat.sendMessage")}
            className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blossom-400 to-blossom-500 text-white shadow-md shadow-blossom-200/60 transition hover:scale-105 hover:shadow-lg disabled:scale-100 disabled:opacity-40"
          >
            {sending ? (
              <span className="text-xs font-bold">…</span>
            ) : (
              <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h13.5" />
              </svg>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
