"use client";

import { useState } from "react";
import type { ChatMatchCard } from "@/lib/api";
import { normalizeGender } from "@/lib/matchProfile";
import { profileAvatarUrl } from "@/lib/profileAvatar";

type Props = {
  card: ChatMatchCard;
  size?: "sm" | "md" | "lg";
};

const sizeConfig = {
  sm: {
    box: "h-14 w-14",
    ring: "ring-2 ring-white/90",
    shadow: "shadow-md",
  },
  md: {
    box: "h-20 w-20",
    ring: "ring-[3px] ring-white",
    shadow: "shadow-lg shadow-lavender-200/40",
  },
  lg: {
    box: "h-28 w-28",
    ring: "ring-4 ring-white",
    shadow: "shadow-xl shadow-lavender-200/50",
  },
};

type GenderKind = "male" | "female" | "unknown";

function avatarTheme(gender: GenderKind) {
  if (gender === "female") {
    return {
      gradient: "from-blossom-400 via-blossom-500 to-rose-500",
      glow: "bg-blossom-300/30",
      label: "Female profile",
    };
  }
  if (gender === "male") {
    return {
      gradient: "from-sky-400 via-sky-500 to-indigo-600",
      glow: "bg-sky-300/30",
      label: "Male profile",
    };
  }
  return {
    gradient: "from-lavender-400 via-lavender-500 to-lavender-700",
    glow: "bg-lavender-300/30",
    label: "Profile",
  };
}

function MalePlaceholderIcon() {
  return (
    <svg viewBox="0 0 64 64" className="h-full w-full" aria-hidden>
      <circle cx="32" cy="22" r="11" fill="white" fillOpacity="0.96" />
      <path
        d="M10 56c0-10.5 9.5-19 22-19s22 8.5 22 19"
        fill="white"
        fillOpacity="0.96"
      />
    </svg>
  );
}

function FemalePlaceholderIcon() {
  return (
    <svg viewBox="0 0 64 64" className="h-full w-full" aria-hidden>
      <path
        d="M32 8c-11.5 0-17 8-17 16.5V27c0 2.8 1.2 5.3 3.2 7-2.8 2-6.2 7.5-6.2 15H52c0-7.5-3.4-13-6.2-15 2-1.7 3.2-4.2 3.2-7v-2.5C49 16 43.5 8 32 8z"
        fill="white"
        fillOpacity="0.96"
      />
      <ellipse cx="32" cy="26" rx="6.5" ry="7.5" fill="black" fillOpacity="0.07" />
    </svg>
  );
}

function NeutralPlaceholderIcon() {
  return (
    <svg viewBox="0 0 64 64" className="h-full w-full" aria-hidden>
      <circle cx="32" cy="24" r="10" fill="white" fillOpacity="0.94" />
      <path
        d="M14 54c0-9 8-16 18-16s18 7 18 16"
        fill="white"
        fillOpacity="0.94"
      />
    </svg>
  );
}

function PlaceholderIcon({ gender }: { gender: GenderKind }) {
  if (gender === "female") return <FemalePlaceholderIcon />;
  if (gender === "male") return <MalePlaceholderIcon />;
  return <NeutralPlaceholderIcon />;
}

function AvatarPlaceholder({
  gender,
  cfg,
  theme,
}: {
  gender: GenderKind;
  cfg: (typeof sizeConfig)[keyof typeof sizeConfig];
  theme: ReturnType<typeof avatarTheme>;
}) {
  return (
    <>
      <div
        className={`absolute -inset-0.5 rounded-full ${theme.glow} blur-[2px]`}
        aria-hidden
      />
      <div
        className={`relative flex h-full w-full items-center justify-center overflow-hidden rounded-full bg-gradient-to-br ${theme.gradient} ${cfg.ring} ${cfg.shadow}`}
      >
        <div
          className="absolute inset-0 bg-gradient-to-t from-black/10 via-transparent to-white/20"
          aria-hidden
        />
        <div className="relative flex h-[62%] w-[62%] items-center justify-center">
          <PlaceholderIcon gender={gender} />
        </div>
      </div>
    </>
  );
}

export function MatchProfileAvatar({ card, size = "md" }: Props) {
  const gender = normalizeGender(card);
  const theme = avatarTheme(gender);
  const cfg = sizeConfig[size];
  const [imgFailed, setImgFailed] = useState(false);
  const showImage = !imgFailed;

  return (
    <div
      className={`relative shrink-0 ${cfg.box}`}
      role="img"
      aria-label={theme.label}
    >
      {showImage ? (
        <img
          src={profileAvatarUrl(card, size)}
          alt=""
          className={`relative h-full w-full rounded-full object-cover ${cfg.ring} ${cfg.shadow}`}
          loading="lazy"
          decoding="async"
          onError={() => setImgFailed(true)}
        />
      ) : (
        <AvatarPlaceholder gender={gender} cfg={cfg} theme={theme} />
      )}
    </div>
  );
}
