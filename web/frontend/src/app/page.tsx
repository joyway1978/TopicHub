'use client';

import { useQuery } from '@tanstack/react-query';
import { TopicList } from '@/components/TopicList';
import { fetchTopics } from '@/lib/api';

/**
 * Home page - displays trending topics from all platforms
 */
export default function Home() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['topics', 'all'],
    queryFn: () => fetchTopics(undefined, 20),
  });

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
        <h1 className="text-3xl font-bold">热门话题</h1>
        <p className="text-muted-foreground mt-2">
          来自各大平台的实时热门话题
        </p>
      </div>
      <TopicList topics={data?.topics || []} isLoading={isLoading} />
    </div>
  );
}
