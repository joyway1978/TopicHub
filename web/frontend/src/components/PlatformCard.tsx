import { cn } from "@/lib/utils";

interface PlatformCardProps {
  name: string;
  displayName: string;
  requiresLogin: boolean;
  topicCount?: number;
  onClick?: () => void;
}

/**
 * PlatformCard component - displays platform information
 * Design System: Surface card with hover effect, platform badge
 */
export function PlatformCard({
  name,
  displayName,
  requiresLogin,
  topicCount,
  onClick,
}: PlatformCardProps) {
  return (
    <div
      onClick={onClick}
      className={cn(
        "p-6 rounded-lg border border-border bg-surface transition-all duration-150",
        onClick && "cursor-pointer card-hover hover:border-primary",
        !onClick && "bg-surface"
      )}
    >
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-h3">{displayName}</h3>
          <p className="text-small text-foreground-secondary mt-1">
            标识: <span className="font-mono">{name}</span>
          </p>
        </div>
        <div className="text-right">
          {requiresLogin ? (
            <span className="inline-flex items-center px-2.5 py-1 rounded-full text-tiny font-medium bg-heat-medium/20 text-heat-medium border border-heat-medium/30">
              需登录
            </span>
          ) : (
            <span className="inline-flex items-center px-2.5 py-1 rounded-full text-tiny font-medium bg-heat-low/20 text-heat-low border border-heat-low/30">
              公开
            </span>
          )}
        </div>
      </div>
      {topicCount !== undefined && (
        <div className="mt-4 pt-4 border-t border-border">
          <p className="text-small text-foreground-secondary">
            话题数量: <span className="font-mono font-medium text-foreground">{topicCount}</span>
          </p>
        </div>
      )}
    </div>
  );
}
