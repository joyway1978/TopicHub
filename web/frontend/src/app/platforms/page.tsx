'use client';

import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { PlatformCard } from '@/components/PlatformCard';
import { fetchPlatforms } from '@/lib/api';

/**
 * Platforms page - displays all available platforms
 */
export default function PlatformsPage() {
  const router = useRouter();
  const { data, isLoading, error } = useQuery({
    queryKey: ['platforms'],
    queryFn: fetchPlatforms,
  });

  if (error) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-destructive">加载失败</h2>
        <p className="text-muted-foreground mt-2">请稍后重试</p>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div>
        <div className="mb-8">
          <h1 className="text-3xl font-bold">平台列表</h1>
          <p className="text-muted-foreground mt-2">加载中...</p>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="p-6 border rounded-lg animate-pulse bg-muted h-32" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-3xl font-bold">平台列表</h1>
        <p className="text-muted-foreground mt-2">
          已接入 {(data as any[] || []).length || 0} 个平台
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {(data as any[] || []).map((platform) => (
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
