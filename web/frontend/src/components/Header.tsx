'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { cn } from '@/lib/utils';

const navItems = [
  { href: '/', label: '首页' },
  { href: '/platforms', label: '平台' },
  { href: '/topics', label: '话题' },
  { href: '/dates', label: '历史' },
];

/**
 * Header component - site navigation header
 * Design System: Sticky header with backdrop blur, surface background
 */
export function Header() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-50 w-full border-b border-border bg-surface/95 backdrop-blur supports-[backdrop-filter]:bg-surface/80">
      <div className="container-custom h-14 flex items-center justify-between">
        <div className="flex items-center gap-8">
          <Link
            href="/"
            className="font-display font-bold text-xl text-foreground hover:opacity-90 transition-opacity"
          >
            Topic<span className="text-primary">Hub</span>
          </Link>
          <nav className="hidden sm:flex items-center gap-1">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  'px-3 py-2.5 rounded-md text-sm font-medium transition-all duration-150 min-h-[44px] flex items-center',
                  pathname === item.href
                    ? 'text-foreground bg-elevated'
                    : 'text-foreground-secondary hover:text-foreground hover:bg-surface'
                )}
              >
                {item.label}
              </Link>
            ))}
          </nav>
        </div>

        {/* Mobile nav */}
        <nav className="flex sm:hidden items-center gap-1">
          {navItems.slice(0, 3).map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                'px-2 py-2 rounded-md text-xs font-medium transition-all duration-150 min-h-[40px] flex items-center',
                pathname === item.href
                  ? 'text-foreground bg-elevated'
                  : 'text-foreground-secondary hover:text-foreground'
              )}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
