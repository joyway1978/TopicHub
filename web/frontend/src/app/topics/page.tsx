'use client';

import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'next/navigation';
import { TopicList } from '@/components/TopicList';
import { fetchTopics, fetchPlatforms } from '@/lib/api';

/**
 * Topics page - displays topics with optional platform filter
 */
export default function TopicsPage() {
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

  const currentPlatform = platformsData?.platforms?.find(
    (p) => p.name === platform
  );

  if (error) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-destructive">加载失败</h2>
        <p className="text-muted-foreground mt-2">请稍后重试</p>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-3xl font-bold">
          {currentPlatform ? currentPlatform.display_name : '全部话题'}
        </h1>
        <p className="text-muted-foreground mt-2">
          {platform
            ? `来自 ${currentPlatform?.display_name || platform} 的热门话题`
            : '来自各大平台的实时热门话题'}
        </p>
      </div>
      <TopicList
        topics={topicsData?.topics || []}
        isLoading={topicsLoading}
        emptyMessage="暂无话题数据"
      />
    </div>
  );
}
