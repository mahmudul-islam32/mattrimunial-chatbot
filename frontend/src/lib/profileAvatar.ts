import type { ChatMatchCard } from "@/lib/api";
import { normalizeGender } from "@/lib/matchProfile";

const PIXEL_SIZE = { sm: 112, md: 160, lg: 224 } as const;

/** Illustrated avatar (Dicebear) or stored `avatar_url` from the profile service. */
export function profileAvatarUrl(
  card: ChatMatchCard,
  size: keyof typeof PIXEL_SIZE = "md",
): string {
  if (card.avatar_url?.trim()) {
    return card.avatar_url.trim();
  }

  const gender = normalizeGender(card);
  const style =
    gender === "female" ? "lorelei" : gender === "male" ? "micah" : "personas";
  const seed = `mattrim-${card.user_id}`;
  const backgroundColor =
    gender === "female"
      ? "ffd5e5,fff0f3"
      : gender === "male"
        ? "c8e6ff,e0e7ff"
        : "e9e0ff,f3f0ff";

  const params = new URLSearchParams({
    seed,
    size: String(PIXEL_SIZE[size]),
    backgroundColor,
    backgroundType: "gradientLinear",
  });

  return `https://api.dicebear.com/9.x/${style}/png?${params.toString()}`;
}
