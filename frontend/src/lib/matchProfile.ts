import type { ChatMatchCard } from "@/lib/api";

export type BiodataField = {
  key: string;
  labelKey: string;
  value: string;
};

export type BiodataSection = {
  id: string;
  titleKey: string;
  fields: BiodataField[];
};

const PUBLIC_SECTIONS: { id: string; titleKey: string; keys: string[] }[] = [
  {
    id: "about",
    titleKey: "matchProfile.sections.about",
    keys: ["intro_about"],
  },
  {
    id: "personal",
    titleKey: "matchProfile.sections.personal",
    keys: ["biodata_type", "marital_status", "intro_age_range", "birth_year", "height"],
  },
  {
    id: "education",
    titleKey: "matchProfile.sections.educationCareer",
    keys: ["education_summary", "occupation", "monthly_income"],
  },
  {
    id: "location",
    titleKey: "matchProfile.sections.location",
    keys: ["district"],
  },
  {
    id: "family",
    titleKey: "matchProfile.sections.family",
    keys: [
      "father_alive",
      "father_profession",
      "mother_alive",
      "mother_profession",
      "brothers_count",
      "sisters_count",
      "family_financial_status",
      "family_religious_condition",
    ],
  },
  {
    id: "religion",
    titleKey: "matchProfile.sections.religion",
    keys: ["religion"],
  },
  {
    id: "partner",
    titleKey: "matchProfile.sections.partner",
    keys: ["partner_preferences", "guardians_agree"],
  },
];

const PERSONAL_SECTION: { id: string; titleKey: string; keys: string[] } = {
  id: "contact",
  titleKey: "matchProfile.sections.contact",
  keys: [
    "intro_name",
    "intro_location",
    "present_address",
    "permanent_address",
    "grew_up_where",
    "brothers_info",
    "sisters_info",
  ],
};

function highlightValue(card: ChatMatchCard, key: string): string | null {
  const row = card.highlights?.find((h) => h.key === key);
  return row?.value?.trim() || null;
}

export function fieldValue(card: ChatMatchCard, key: string): string | null {
  const map: Record<string, string | null | undefined> = {
    education_summary: card.education,
    occupation: card.occupation,
    district: card.district,
    religion: card.religion || highlightValue(card, "religion"),
    intro_age_range: card.age_or_dob,
    birth_year: card.age_or_dob,
    biodata_type:
      highlightValue(card, "biodata_type") ||
      (card.gender === "female" ? "Female" : card.gender === "male" ? "Male" : null),
  };
  const direct = map[key];
  if (direct && String(direct).trim()) return String(direct).trim();
  return highlightValue(card, key);
}

export function normalizeGender(card: ChatMatchCard): "male" | "female" | "unknown" {
  const g = (card.gender || fieldValue(card, "biodata_type") || "").toLowerCase();
  if (g.includes("female") || g.includes("woman") || g.includes("মহিলা") || g.includes("bride")) return "female";
  if (g.includes("male") || g.includes("man") || g.includes("পুরুষ") || g.includes("groom")) return "male";
  return "unknown";
}

function buildSection(
  card: ChatMatchCard,
  spec: { id: string; titleKey: string; keys: string[] },
  extra?: Record<string, string>,
): BiodataSection | null {
  const fields: BiodataField[] = [];
  for (const key of spec.keys) {
    const value = extra?.[key] ?? fieldValue(card, key);
    if (value) fields.push({ key, labelKey: `matchProfile.fields.${key}`, value });
  }
  if (!fields.length) return null;
  return { id: spec.id, titleKey: spec.titleKey, fields };
}

export function buildPublicSections(card: ChatMatchCard): BiodataSection[] {
  return PUBLIC_SECTIONS.map((s) => buildSection(card, s)).filter(Boolean) as BiodataSection[];
}

export function buildPersonalSection(card: ChatMatchCard): BiodataSection | null {
  const personal = card.personal;
  if (!personal) return null;
  const extra: Record<string, string> = {};
  for (const row of personal.highlights ?? []) {
    if (row.value?.trim()) extra[row.key] = row.value.trim();
  }
  const section = buildSection(card, PERSONAL_SECTION, extra);
  if (personal.contact_email?.trim()) {
    section?.fields.push({
      key: "contact_email",
      labelKey: "matchProfile.fields.contact_email",
      value: personal.contact_email.trim(),
    });
  }
  return section && section.fields.length > 0 ? section : null;
}

export type ProfileTeaser = {
  genderKey: string;
  line1: string | null;
  line2: string | null;
  line3: string | null;
};

export function buildTeaser(card: ChatMatchCard): ProfileTeaser {
  const gender = normalizeGender(card);
  const genderKey =
    gender === "female"
      ? "matchProfile.genderFemale"
      : gender === "male"
        ? "matchProfile.genderMale"
        : "matchProfile.genderUnknown";

  const age = fieldValue(card, "intro_age_range") || fieldValue(card, "birth_year");
  const height = fieldValue(card, "height");
  const marital = fieldValue(card, "marital_status");
  const parts1 = [age, height, marital].filter(Boolean);
  const line1 = parts1.length ? parts1.join(" · ") : null;

  const edu = fieldValue(card, "education_summary");
  const occ = fieldValue(card, "occupation");
  const line2 = [edu, occ].filter(Boolean).join(" · ") || null;

  const district = fieldValue(card, "district");
  const religion = fieldValue(card, "religion");
  const line3 = [district, religion].filter(Boolean).join(" · ") || null;

  return { genderKey, line1, line2, line3 };
}
