"use client";

import { useEffect, useMemo, useState } from "react";
import type { BiodataAnswerDisplay } from "@/lib/api";

type Props = {
  rows: BiodataAnswerDisplay[];
  contactEmail?: string | null;
  onSave: (answers: Record<string, string>, contactEmail?: string) => Promise<void>;
  saving?: boolean;
};

export function BiodataEditor({ rows, contactEmail, onSave, saving }: Props) {
  const [email, setEmail] = useState(contactEmail ?? "");
  const initial = useMemo(() => {
    const m: Record<string, string> = {};
    for (const r of rows) m[r.key] = r.answer ?? "";
    return m;
  }, [rows]);
  const [answers, setAnswers] = useState<Record<string, string>>(initial);
  const [filter, setFilter] = useState("");
  const [openSections, setOpenSections] = useState<Record<string, boolean>>({});

  useEffect(() => {
    setAnswers(initial);
    setEmail(contactEmail ?? "");
  }, [initial, contactEmail]);

  const sections = useMemo(() => {
    const map = new Map<string, BiodataAnswerDisplay[]>();
    for (const r of rows) {
      if (filter && !r.question.toLowerCase().includes(filter.toLowerCase()) && !r.answer.toLowerCase().includes(filter.toLowerCase())) {
        continue;
      }
      (map.get(r.section) ?? map.set(r.section, []).get(r.section)!).push(r);
    }
    return Array.from(map.entries());
  }, [rows, filter]);

  const toggleSection = (section: string) => {
    setOpenSections((prev) => ({ ...prev, [section]: !prev[section] }));
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        <input
          type="search"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Filter questions…"
          className="input-field max-w-xs !py-2"
        />
        <button
          type="button"
          disabled={saving}
          onClick={() => void onSave(answers, email.trim() || undefined)}
          className="btn-primary !py-2"
        >
          {saving ? "Saving…" : "Save biodata"}
        </button>
      </div>

      {contactEmail !== undefined && (
        <label className="block text-sm">
          <span className="font-bold text-ink">Contact email</span>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="input-field mt-1.5"
          />
        </label>
      )}

      <div className="space-y-3">
        {sections.map(([section, items]) => {
          const open = openSections[section] ?? true;
          return (
            <div key={section} className="glass-card overflow-hidden !rounded-2xl !p-0">
              <button
                type="button"
                onClick={() => toggleSection(section)}
                className="flex w-full items-center justify-between px-4 py-3 text-left font-display text-sm font-semibold text-lavender-800"
              >
                {section}
                <span className="text-xs text-ink-muted">{open ? "−" : "+"}</span>
              </button>
              {open && (
                <div className="space-y-3 border-t border-lavender-100 px-4 pb-4 pt-3">
                  {items.map((row) => (
                    <label key={row.key} className="block text-sm">
                      <span className="font-bold text-ink">{row.question}</span>
                      <textarea
                        rows={row.answer.length > 80 ? 3 : 2}
                        value={answers[row.key] ?? ""}
                        onChange={(e) => setAnswers((prev) => ({ ...prev, [row.key]: e.target.value }))}
                        className="input-field mt-1.5 resize-y !text-sm"
                      />
                    </label>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
