'use client';

import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { PlatformCard } from '@/components/PlatformCard';
import { fetchPlatforms } from '@/lib/api';

/**
 * Platforms page - displays all available platforms
 * Design System: Grid layout with platform cards
 */
export default function PlatformsPage() {
  const router = useRouter();
  const { data, isLoading, error } = useQuery({
    queryKey: ['platforms'],
    queryFn: fetchPlatforms,
  });

  if (error) {
    return (
      <div className="text-center py-16">
        <div className="text-4xl mb-4">⚠️</div>
        <h2 className="text-h3 font-semibold text-heat-high mb-2">加载失败</h2>
        <p className="text-foreground-secondary">请稍后重试</p>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div>
        <div className="mb-8">
          <h1 className="font-display text-h1 font-bold gradient-text mb-3">平台列表</h1>
          <p className="text-body text-foreground-secondary">加载中...</p>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="p-6 rounded-lg bg-surface border border-border h-32 skeleton" />
          ))}
        </div>
      </div>
    );
  }

  // API returns array directly or { platforms: [...] }
  const platforms = Array.isArray(data) ? data : (data?.platforms || []);

  return (
    <div>
      <div className="mb-8">
        <h1 className="font-display text-h1 font-bold gradient-text mb-3">平台列表</h1>
        <p className="text-body text-foreground-secondary">
          已接入 {platforms.length} 个平台
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {platforms.map((platform: any) => (
          <PlatformCard
            key={platform.name}
            name={platform.name}
            displayName={platform.display_name}
            requiresLogin={platform.requires_login}
            onClick={() => router.push(`/topics?platform=${platform.name}`)}
          />
        ))}
      </div>
    </div>
  );
}
