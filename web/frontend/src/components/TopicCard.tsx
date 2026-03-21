'use client';

import { useEffect, useState } from 'react';
import { cn } from "@/lib/utils";

interface TopicCardProps {
  title: string;
  rank: number;
  hotValue?: string;
  platform: string;
  url?: string;
  category?: string;
  createdAt?: string;
}

/**
 * Get heat level based on hot value string
 * Parses values like "125万热度", "89.5万", "1234"
 */
function getHeatLevel(hotValue?: string): 'high' | 'medium' | 'low' {
  if (!hotValue) return 'low';

  // Extract number from string
  const match = hotValue.match(/(\d+\.?\d*)/);
  if (!match) return 'low';

  const num = parseFloat(match[1]);

  // Check if it contains "万" (ten thousand)
  if (hotValue.includes('万')) {
    if (num >= 1000) return 'high';
    if (num >= 100) return 'medium';
    return 'low';
  }

  // Plain numbers (assume smaller scale)
  if (num >= 1000000) return 'high';
  if (num >= 100000) return 'medium';
  return 'low';
}

/**
 * Format relative time from date string
 */
function formatRelativeTime(dateStr?: string): string {
  if (!dateStr) return '';

  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return '刚刚';
  if (diffMins < 60) return `${diffMins}分钟前`;
  if (diffHours < 24) return `${diffHours}小时前`;
  if (diffDays < 7) return `${diffDays}天前`;
  return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' });
}

/**
 * TopicCard component - displays a single topic with rank, title, and metadata
 * Design System: Grid layout with vertical heat bar, platform badge, ranking
 */
export function TopicCard({ title, rank, hotValue, platform, url, category, createdAt }: TopicCardProps) {
  const heatLevel = getHeatLevel(hotValue);
  const [relativeTime, setRelativeTime] = useState<string>('');

  // Format time on client-side only to avoid hydration mismatch
  useEffect(() => {
    if (createdAt) {
      setRelativeTime(formatRelativeTime(createdAt));
    }
  }, [createdAt]);

  return (
    <div className="card-hover border-b border-border last:border-b-0">
      <div className="topic-grid py-4">
        {/* Rank */}
        <div
          className={cn(
            "rank",
            rank <= 3 && "rank-top",
            rank === 1 && "rank-1",
            rank === 2 && "rank-2",
            rank === 3 && "rank-3"
          )}
        >
          {rank <= 3 ? (
            <span className="flex items-center justify-center gap-1">
              {rank === 1 && '🔥'}
              {rank}
            </span>
          ) : (
            rank
          )}
        </div>

        {/* Content */}
        <div className="min-w-0 overflow-hidden">
          <h3 className="font-medium text-base leading-relaxed mb-1 truncate">
            {url ? (
              <a
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="hover:text-primary transition-colors duration-150 flex items-center min-h-[44px] py-2 -my-2 group"
                title={title}
              >
                <span className="truncate">{title}</span>
                <svg
                  className="ml-2 w-4 h-4 text-foreground-muted opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
                  />
                </svg>
              </a>
            ) : (
              <span className="flex items-center min-h-[44px] py-2 -my-2">{title}</span>
            )}
          </h3>
          <div className="flex items-center gap-3 flex-wrap">
            <span className="platform-badge">
              {platform}
            </span>
            {category && (
              <span className="text-tiny text-foreground-muted">
                {category}
              </span>
            )}
          </div>
        </div>

        {/* Heat Bar */}
        <div className={cn("heat-bar", `heat-${heatLevel}`)}>
          <div className="heat-visual" />
          {hotValue && (
            <span className="font-mono text-small text-foreground-secondary whitespace-nowrap">
              {hotValue}
            </span>
          )}
        </div>

        {/* Time */}
        <div className="topic-time text-tiny text-foreground-muted whitespace-nowrap">
          {relativeTime || (createdAt ? '--' : '--')}
        </div>
      </div>
    </div>
  );
}
