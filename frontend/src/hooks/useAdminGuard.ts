"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { clearToken, fetchAuthMe, getToken } from "@/lib/api";

export function useAdminGuard() {
  const router = useRouter();
  const [ready, setReady] = useState(false);

  const check = useCallback(async () => {
    if (!getToken()) {
      router.replace("/admin/login");
      return;
    }
    try {
      const me = await fetchAuthMe();
      if (!me.is_admin) {
        clearToken();
        router.replace("/admin/login");
        return;
      }
      setReady(true);
    } catch {
      clearToken();
      router.replace("/admin/login");
    }
  }, [router]);

  useEffect(() => {
    void check();
  }, [check]);

  return ready;
}
