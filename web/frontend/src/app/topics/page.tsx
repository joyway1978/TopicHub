'use client';

import { Suspense } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'next/navigation';
import { TopicList } from '@/components/TopicList';
import { fetchTopics, fetchPlatforms } from '@/lib/api';

/**
 * Topics page content - uses useSearchParams
 */
function TopicsContent() {
  const searchParams = useSearchParams();
  const platform = searchParams.get('platform') || undefined;

  const { data: topicsData, isLoading: topicsLoading, error } = useQuery({
    queryKey: ['topics', platform || 'all'],
    queryFn: () => fetchTopics(platform, 50),
  });

  const { data: platformsData } = useQuery({
    queryKey: ['platforms'],
    queryFn: fetchPlatforms,
  });

  const currentPlatform = (platformsData?.platforms || []).find(
    (p: any) => p.name === platform
  );

  if (error) {
    return (
      <div className="text-center py-16">
        <div className="text-4xl mb-4">⚠️</div>
        <h2 className="text-h3 font-semibold text-heat-high mb-2">加载失败</h2>
        <p className="text-foreground-secondary">请稍后重试</p>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-8">
        <h1 className="font-display text-h1 font-bold gradient-text mb-3">
          {currentPlatform ? currentPlatform.display_name : '全部话题'}
        </h1>
        <p className="text-body text-foreground-secondary">
          {platform
            ? `来自 ${currentPlatform?.display_name || platform} 的热门话题`
            : '来自各大平台的实时热门话题'}
        </p>
      </div>
      <TopicList
        topics={topicsData?.items || []}
        isLoading={topicsLoading}
        emptyMessage="暂无话题数据"
      />
    </div>
  );
}

/**
 * Topics page - displays topics with optional platform filter
 * Design System: Platform-filtered topic list with header
 */
export default function TopicsPage() {
  return (
    <Suspense fallback={
      <div>
        <div className="mb-8">
          <div className="h-10 w-48 skeleton rounded mb-3" />
          <div className="h-6 w-64 skeleton rounded" />
        </div>
        <div className="bg-surface rounded-lg border border-border overflow-hidden">
          <div className="h-12 bg-elevated border-b border-border" />
          <div className="p-6 space-y-4">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="h-16 skeleton rounded" />
            ))}
          </div>
        </div>
      </div>
    }>
      <TopicsContent />
    </Suspense>
  );
}
