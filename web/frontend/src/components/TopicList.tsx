'use client';

import { TopicCard } from './TopicCard';
import type { Topic } from '@/lib/api';

interface TopicListProps {
  topics: Topic[];
  isLoading?: boolean;
  emptyMessage?: string;
}

/**
 * TopicList component - displays a list of topics
 */
export function TopicList({ topics, isLoading, emptyMessage = '暂无话题数据' }: TopicListProps) {
  if (isLoading) {
    return (
      <div className="space-y-4">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="p-4 border rounded-lg animate-pulse bg-muted">
            <div className="flex items-center gap-4">
              <div className="w-8 h-8 bg-muted-foreground/20 rounded" />
              <div className="flex-1 space-y-2">
                <div className="h-5 bg-muted-foreground/20 rounded w-3/4" />
                <div className="h-4 bg-muted-foreground/20 rounded w-1/4" />
              </div>
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (!topics || topics.length === 0) {
    return (
      <div className="text-center py-12 text-muted-foreground">
        {emptyMessage}
      </div>
    );
  }

  return (
    <div className="grid gap-4">
      {topics.map((topic) => (
        <TopicCard
          key={topic.id}
          title={topic.title}
          rank={topic.rank}
          hotValue={topic.hot_value}
          platform={topic.platform}
          url={topic.url}
          category={topic.category}
        />
      ))}
    </div>
  );
}
