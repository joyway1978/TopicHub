'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { TopicList } from '@/components/TopicList';
import { fetchTopics } from '@/lib/api';
import { cn } from '@/lib/utils';

/**
 * Dates page - allows filtering topics by date
 * Design System: Date filter buttons with custom date picker
 */
export default function DatesPage() {
  const [selectedDate, setSelectedDate] = useState<string>(() => {
    // Default to today
    return new Date().toISOString().split('T')[0];
  });

  const { data, isLoading, error } = useQuery({
    queryKey: ['topics', 'date', selectedDate],
    queryFn: () => fetchTopics(undefined, 50, selectedDate),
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

  // Generate last 7 days for quick selection
  const last7Days = Array.from({ length: 7 }, (_, i) => {
    const date = new Date();
    date.setDate(date.getDate() - i);
    return date.toISOString().split('T')[0];
  });

  const formatDateLabel = (dateStr: string) => {
    const date = new Date(dateStr);
    const today = new Date().toISOString().split('T')[0];
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);

    if (dateStr === today) return '今天';
    if (dateStr === yesterday.toISOString().split('T')[0]) return '昨天';
    return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' });
  };

  return (
    <div>
      <div className="mb-8">
        <h1 className="font-display text-h1 font-bold gradient-text mb-3">历史话题</h1>
        <p className="text-body text-foreground-secondary">
          按日期查看热门话题
        </p>
      </div>

      {/* Date Filter */}
      <div className="mb-8 space-y-6">
        <div>
          <p className="text-small font-semibold uppercase tracking-wider text-foreground-muted mb-3">
            快速选择
          </p>
          <div className="flex flex-wrap gap-2">
            {last7Days.map((date) => (
              <button
                key={date}
                onClick={() => setSelectedDate(date)}
                className={cn(
                  "px-4 py-2 rounded-lg text-sm font-medium transition-all duration-150",
                  selectedDate === date
                    ? "bg-primary text-white shadow-md"
                    : "bg-surface border border-border text-foreground-secondary hover:text-foreground hover:border-primary"
                )}
              >
                {formatDateLabel(date)}
              </button>
            ))}
          </div>
        </div>

        <div>
          <p className="text-small font-semibold uppercase tracking-wider text-foreground-muted mb-3">
            自定义日期
          </p>
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            className="px-4 py-2 rounded-lg bg-surface border border-border text-foreground focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent"
          />
        </div>
      </div>

      {/* Topic List */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-h3 font-semibold">
            {formatDateLabel(selectedDate)} 的热门话题
          </h2>
          <span className="text-small text-foreground-muted">
            共 {data?.items?.length || 0} 条
          </span>
        </div>
        <TopicList
          topics={data?.items || []}
          isLoading={isLoading}
          emptyMessage={`${formatDateLabel(selectedDate)} 暂无话题数据`}
        />
      </div>
    </div>
  );
}
