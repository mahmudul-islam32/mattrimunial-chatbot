"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { getToken } from "@/lib/api";

/** Send authenticated users to chat — they should not see onboarding, matches, or auth forms. */
export function useRedirectSignedInToChat() {
  const router = useRouter();
  useEffect(() => {
    if (getToken()) router.replace("/chat");
  }, [router]);
}
