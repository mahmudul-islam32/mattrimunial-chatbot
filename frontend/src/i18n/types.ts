export type Locale = "en" | "bn";

export const LOCALES: { code: Locale; label: string; native: string }[] = [
  { code: "en", label: "English", native: "English" },
  { code: "bn", label: "Bengali", native: "বাংলা" },
];

export const LOCALE_STORAGE_KEY = "mattrimunial_locale";
