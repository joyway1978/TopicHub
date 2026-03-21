import { cn } from "@/lib/utils";

interface TopicCardProps {
  title: string;
  rank: number;
  hotValue?: string;
  platform: string;
  url?: string;
  category?: string;
}

/**
 * TopicCard component - displays a single topic with rank, title, and metadata
 */
export function TopicCard({ title, rank, hotValue, platform, url, category }: TopicCardProps) {
  const rankColorClass = cn(
    "text-2xl font-bold w-8 text-center",
    rank === 1 && "text-yellow-500",
    rank === 2 && "text-gray-400",
    rank === 3 && "text-amber-600",
    rank > 3 && "text-slate-600"
  );

  return (
    <div className="p-4 border rounded-lg hover:shadow-md transition-shadow bg-card">
      <div className="flex items-center gap-4">
        <span className={rankColorClass}>{rank}</span>
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-lg truncate">
            {url ? (
              <a
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="hover:text-primary hover:underline"
              >
                {title}
              </a>
            ) : (
              title
            )}
          </h3>
          <div className="flex items-center gap-2 text-sm text-muted-foreground mt-1">
            <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-secondary">
              {platform}
            </span>
            {category && (
              <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-accent">
                {category}
              </span>
            )}
            {hotValue && <span>· {hotValue}</span>}
          </div>
        </div>
      </div>
    </div>
  );
}
