'use client';

import { useQuery } from '@tanstack/react-query';
import { TopicList } from '@/components/TopicList';
import { fetchTopics } from '@/lib/api';

/**
 * Home page - displays trending topics from all platforms
 * Design System: Hero section with gradient text, clean topic list
 */
export default function Home() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['topics', 'all'],
    queryFn: () => fetchTopics(undefined, 20),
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

  return (
    <div>
      {/* Hero Section */}
      <div className="mb-8">
        <h1 className="font-display text-h1 font-bold gradient-text mb-3">
          热门话题
        </h1>
        <p className="text-body text-foreground-secondary">
          来自各大平台的实时热门话题 · 共 {data?.total || 0} 条
        </p>
      </div>

      {/* Topic List */}
      <TopicList topics={data?.items || []} isLoading={isLoading} />
    </div>
  );
}
