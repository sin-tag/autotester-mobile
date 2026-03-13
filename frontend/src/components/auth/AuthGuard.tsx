"use client";

import { useAuthStore } from "@/lib/auth";
import { useRouter, usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";

const publicPaths = ["/login", "/register"];

export function AuthGuard({ children }: { children: ReactNode }) {
  const { accessToken } = useAuthStore();
  const router = useRouter();
  const pathname = usePathname();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!mounted) return;

    const isPublic = publicPaths.some((p) => pathname.startsWith(p));

    if (!accessToken && !isPublic) {
      router.replace("/login");
    } else if (accessToken && isPublic) {
      router.replace("/");
    }
  }, [accessToken, pathname, router, mounted]);

  // Don't render until hydrated to avoid flash
  if (!mounted) {
    return null;
  }

  const isPublic = publicPaths.some((p) => pathname.startsWith(p));
  if (!accessToken && !isPublic) return null;
  if (accessToken && isPublic) return null;

  return <>{children}</>;
}
