"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTheme } from "./ThemeContext";
import {
  LayoutDashboard,
  Shield,
  Beaker,
  Brain,
  DollarSign,
  Settings,
  Zap,
  Sun,
  Moon,
  Activity,
} from "lucide-react";

export default function Sidebar() {
  const pathname = usePathname();
  const { theme, toggleTheme } = useTheme();

  const navItems = [
    { name: "Overview", href: "/", icon: <LayoutDashboard size={20} /> },
    { name: "Security & Vault", href: "/security", icon: <Shield size={20} /> },
    { name: "Experiments & A/B", href: "/experiments", icon: <Beaker size={20} /> },
    { name: "JEPA Latent AI", href: "/jepa", icon: <Brain size={20} /> },
    { name: "Cost & Budget", href: "/billing", icon: <DollarSign size={20} /> },
    { name: "Settings & BYOM", href: "/settings", icon: <Settings size={20} /> },
  ];

  return (
    <aside className="w-64 h-screen theme-sidebar flex flex-col justify-between p-5 fixed top-0 left-0 z-50">
      {/* Top Section */}
      <div className="flex flex-col space-y-8">
        {/* Logo & Brand */}
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-[#494fdf] flex items-center justify-center text-white shadow-lg shadow-[#494fdf]/30">
              <Zap size={22} className="fill-white" />
            </div>
            <div>
              <span className="text-lg font-extrabold tracking-tight block leading-none">
                Cerberus
              </span>
              <span className="text-xs text-[var(--color-primary)] font-semibold tracking-wider uppercase">
                AI Gateway
              </span>
            </div>
          </div>
          <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-[rgba(73,79,223,0.15)] text-[#494fdf] border border-[#494fdf]/30">
            v2.5
          </span>
        </div>

        {/* Status Indicator */}
        <div className="flex items-center space-x-2 px-3 py-2 rounded-lg bg-[rgba(0,168,126,0.1)] border border-[#00a87e]/20 text-xs font-semibold text-[#00a87e]">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#00a87e] opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-[#00a87e]"></span>
          </span>
          <Activity size={14} />
          <span>Gateway Active (0.8ms)</span>
        </div>

        {/* Navigation Items */}
        <nav className="flex flex-col space-y-1.5">
          {navItems.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.name}
                href={item.href}
                className={`flex items-center space-x-3 px-4 py-3 rounded-xl text-sm font-semibold transition-all duration-150 ${
                  isActive
                    ? "bg-[#494fdf] text-white shadow-md shadow-[#494fdf]/25"
                    : "theme-text-muted hover:text-[var(--text-main)] hover:bg-[rgba(255,255,255,0.06)]"
                }`}
              >
                {item.icon}
                <span>{item.name}</span>
              </Link>
            );
          })}
        </nav>
      </div>

      {/* Bottom Section: Theme Toggle & Profile */}
      <div className="flex flex-col space-y-4 pt-4 border-t border-[var(--border-color)]">
        {/* Theme Toggle Button */}
        <button
          onClick={toggleTheme}
          className="flex items-center justify-between px-4 py-2.5 rounded-xl border border-[var(--border-color)] theme-card-hover text-xs font-bold transition-all"
        >
          <div className="flex items-center space-x-2">
            {theme === "dark" ? (
              <Moon size={16} className="text-[#494fdf]" />
            ) : (
              <Sun size={16} className="text-[#ec7e00]" />
            )}
            <span>{theme === "dark" ? "Stark Dark Mode" : "Clean Light Mode"}</span>
          </div>
          <span className="text-[10px] px-2 py-0.5 rounded bg-[rgba(255,255,255,0.1)] uppercase">
            Toggle
          </span>
        </button>

        {/* User / Tenant Info */}
        <div className="flex items-center space-x-3 px-2">
          <div className="w-8 h-8 rounded-full bg-[#494fdf] flex items-center justify-center font-extrabold text-white text-xs">
            C
          </div>
          <div className="flex flex-col overflow-hidden">
            <span className="text-xs font-bold truncate">Enterprise Tenant</span>
            <span className="text-[10px] theme-text-muted truncate">
              cerberus-demo-key
            </span>
          </div>
        </div>
      </div>
    </aside>
  );
}
