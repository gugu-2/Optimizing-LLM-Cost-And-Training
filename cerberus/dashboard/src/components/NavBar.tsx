"use client";

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Shield, Zap, LayoutDashboard, Beaker } from 'lucide-react';

export default function NavBar() {
  const pathname = usePathname();

  const navItems = [
    { name: 'Overview', href: '/', icon: <LayoutDashboard size={18} /> },
    { name: 'Security Center', href: '/security', icon: <Shield size={18} /> },
    { name: 'Experiments', href: '/experiments', icon: <Beaker size={18} /> },
  ];

  return (
    <nav className="w-full bg-[#16181a] border-b border-[rgba(255,255,255,0.06)] px-6 py-4 flex items-center justify-between sticky top-0 z-50">
      <div className="flex items-center space-x-2">
        <Zap className="text-[#494fdf]" size={24} />
        <span className="text-xl font-bold tracking-tight text-white">Cerberus</span>
      </div>
      
      <div className="flex items-center space-x-1">
        {navItems.map((item) => {
          const isActive = pathname === item.href;
          return (
            <Link
              key={item.name}
              href={item.href}
              className={`flex items-center space-x-2 px-4 py-2 rounded-full text-sm font-semibold transition-colors ${
                isActive 
                  ? 'bg-[var(--color-primary)] text-white' 
                  : 'text-[#8d969e] hover:text-white hover:bg-[rgba(255,255,255,0.06)]'
              }`}
            >
              {item.icon}
              <span>{item.name}</span>
            </Link>
          );
        })}
      </div>

      <div className="flex items-center">
        <div className="w-8 h-8 rounded-full bg-[#494fdf] flex items-center justify-center text-sm font-bold text-white">
          A
        </div>
      </div>
    </nav>
  );
}
