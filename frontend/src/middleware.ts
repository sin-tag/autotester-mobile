import { NextRequest, NextResponse } from "next/server";

const publicPaths = ["/login", "/register"];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Auth pages are always accessible (client-side store handles redirect if already logged in)
  if (publicPaths.some((p) => pathname.startsWith(p))) {
    return NextResponse.next();
  }

  // For all other routes, let client-side auth handle protection
  // (We can't read Zustand/localStorage from middleware, so the AuthGuard component handles it)
  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next|favicon.ico|api).*)"],
};
