'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { TopicList } from '@/components/TopicList';
import { fetchTopics } from '@/lib/api';
import { cn } from '@/lib/utils';

/**
 * Dates page - allows filtering topics by date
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
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-destructive">加载失败</h2>
        <p className="text-muted-foreground mt-2">请稍后重试</p>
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
        <h1 className="text-3xl font-bold">历史话题</h1>
        <p className="text-muted-foreground mt-2">
          按日期查看热门话题
        </p>
      </div>

      {/* Date Filter */}
      <div className="mb-8 space-y-4">
        <div>
          <p className="text-sm font-medium text-muted-foreground mb-3">快速选择</p>
          <div className="flex flex-wrap gap-2">
            {last7Days.map((date) => (
              <button
                key={date}
                onClick={() => setSelectedDate(date)}
                className={cn(
                  "px-4 py-2 rounded-lg text-sm font-medium transition-all",
                  selectedDate === date
                    ? "bg-primary text-primary-foreground shadow-md"
                    : "bg-secondary text-secondary-foreground hover:bg-secondary/80"
                )}
              >
                {formatDateLabel(date)}
              </button>
            ))}
          </div>
        </div>

        <div>
          <p className="text-sm font-medium text-muted-foreground mb-3">自定义日期</p>
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            className="px-4 py-2 border rounded-lg bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-primary"
          />
        </div>
      </div>

      {/* Topic List */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">
            {formatDateLabel(selectedDate)} 的热门话题
          </h2>
          <span className="text-sm text-muted-foreground">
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
