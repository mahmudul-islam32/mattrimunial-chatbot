import type { ReactNode } from "react";

type PageCardProps = {
  title: string;
  subtitle?: string;
  children: ReactNode;
  emoji?: string;
};

export function PageCard({ title, subtitle, children, emoji = "✨" }: PageCardProps) {
  return (
    <div className="glass-card p-8 sm:p-10">
      <div className="mb-6 text-center sm:text-left">
        <span
          className="mb-4 inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-lavender-100 to-blossom-100 text-2xl shadow-bubble"
          aria-hidden
        >
          {emoji}
        </span>
        <h1 className="font-display text-2xl font-semibold text-ink sm:text-3xl">{title}</h1>
        {subtitle && <p className="page-subtitle">{subtitle}</p>}
      </div>
      {children}
    </div>
  );
}
