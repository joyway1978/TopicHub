'use client';

import { useEffect, useState } from 'react';
import { TopicCard } from './TopicCard';
import type { Topic } from '@/lib/api';

interface TopicListProps {
  topics: Topic[];
  isLoading?: boolean;
  emptyMessage?: string;
}

/**
 * Skeleton loader for topic items
 */
function TopicSkeleton() {
  return (
    <div className="topic-grid py-4 border-b border-border">
      <div className="skeleton w-8 h-8 rounded mx-auto" />
      <div className="space-y-2">
        <div className="skeleton h-5 rounded w-3/4" />
        <div className="skeleton h-4 rounded w-1/4" />
      </div>
      <div className="skeleton w-16 h-6 rounded" />
      <div className="skeleton w-12 h-4 rounded" />
    </div>
  );
}

/**
 * Animated topic item with client-side only animation delay
 */
function AnimatedTopicItem({ topic, index }: { topic: Topic; index: number }) {
  const [isVisible, setIsVisible] = useState(true);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    // Only animate on client-side after mount
    setMounted(true);
  }, []);

  return (
    <div
      className={`transition-all duration-300 ${
        mounted ? 'opacity-100 translate-y-0' : 'opacity-95'
      }`}
      style={{ transitionDelay: mounted ? `${Math.min(index * 30, 300)}ms` : '0ms' }}
    >
      <TopicCard
        title={topic.title}
        rank={topic.rank}
        hotValue={topic.hot_value}
        platform={topic.platform}
        url={topic.url}
        category={topic.category}
        createdAt={topic.created_at}
      />
    </div>
  );
}

/**
 * TopicList component - displays a list of topics
 * Design System: Clean list with consistent spacing, surface background
 */
export function TopicList({ topics, isLoading, emptyMessage = '暂无话题数据' }: TopicListProps) {
  if (isLoading) {
    return (
      <div className="bg-surface rounded-lg border border-border overflow-hidden">
        <div className="topic-grid px-6 py-3 bg-elevated border-b border-border">
          <div className="text-tiny font-semibold uppercase tracking-wider text-foreground-muted">排名</div>
          <div className="text-tiny font-semibold uppercase tracking-wider text-foreground-muted">话题</div>
          <div className="text-tiny font-semibold uppercase tracking-wider text-foreground-muted">热度</div>
          <div className="text-tiny font-semibold uppercase tracking-wider text-foreground-muted">时间</div>
        </div>
        <div className="px-6">
          {Array.from({ length: 5 }).map((_, i) => (
            <TopicSkeleton key={i} />
          ))}
        </div>
      </div>
    );
  }

  if (!topics || topics.length === 0) {
    return (
      <div className="text-center py-16 text-foreground-secondary">
        <div className="text-4xl mb-4">📭</div>
        <p>{emptyMessage}</p>
      </div>
    );
  }

  return (
    <div className="bg-surface rounded-lg border border-border overflow-hidden">
      {/* Header */}
      <div className="topic-grid px-6 py-3 bg-elevated border-b border-border">
        <div className="text-tiny font-semibold uppercase tracking-wider text-foreground-muted">排名</div>
        <div className="text-tiny font-semibold uppercase tracking-wider text-foreground-muted">话题</div>
        <div className="text-tiny font-semibold uppercase tracking-wider text-foreground-muted">热度</div>
        <div className="text-tiny font-semibold uppercase tracking-wider text-foreground-muted">时间</div>
      </div>

      {/* List */}
      <div className="px-6">
        {topics.map((topic, index) => (
          <AnimatedTopicItem key={topic.id} topic={topic} index={index} />
        ))}
      </div>
    </div>
  );
}
