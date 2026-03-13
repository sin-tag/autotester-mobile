"use client";

import { Smartphone, Menu } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FileText,
  Play,
  Brain,
  GitBranch,
  DollarSign,
  MessageSquare,
  Settings,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { UserMenu } from "@/components/auth/UserMenu";

const navItems = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/chat", label: "Chat", icon: MessageSquare },
  { href: "/test-cases", label: "Test Cases", icon: FileText },
  { href: "/test-runs", label: "Test Runs", icon: Play },
  { href: "/devices", label: "Devices", icon: Smartphone },
  { href: "/llm-config", label: "LLM Config", icon: Brain },
  { href: "/cicd", label: "CI/CD", icon: GitBranch },
  { href: "/cost-analytics", label: "Cost Analytics", icon: DollarSign },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Header() {
  const pathname = usePathname();

  return (
    <header className="flex h-16 items-center justify-between border-b px-6 md:hidden">
      <Link href="/" className="flex items-center gap-2 font-semibold">
        <Smartphone className="h-5 w-5 text-primary" />
        <span>AutoTester</span>
      </Link>
      <div className="flex items-center gap-2">
        <UserMenu />
        <Sheet>
          <SheetTrigger asChild>
            <Button variant="ghost" size="icon">
              <Menu className="h-5 w-5" />
            </Button>
          </SheetTrigger>
          <SheetContent side="left" className="w-64 p-3">
            <nav className="mt-6 flex flex-col gap-1">
              {navItems.map(({ href, label, icon: Icon }) => {
                const isActive =
                  href === "/" ? pathname === "/" : pathname.startsWith(href);
                return (
                  <Link
                    key={href}
                    href={href}
                    className={cn(
                      "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                      isActive
                        ? "bg-primary/10 text-primary"
                        : "text-muted-foreground hover:bg-accent hover:text-foreground"
                    )}
                  >
                    <Icon className="h-4 w-4" />
                    {label}
                  </Link>
                );
              })}
            </nav>
          </SheetContent>
        </Sheet>
      </div>
    </header>
  );
}
