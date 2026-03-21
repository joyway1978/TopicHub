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
        "p-6 border rounded-lg transition-all",
        onClick && "cursor-pointer hover:shadow-md hover:border-primary",
        !onClick && "bg-card"
      )}
    >
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-xl">{displayName}</h3>
          <p className="text-sm text-muted-foreground mt-1">
            标识: {name}
          </p>
        </div>
        <div className="text-right">
          {requiresLogin ? (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
              需登录
            </span>
          ) : (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
              公开
            </span>
          )}
        </div>
      </div>
      {topicCount !== undefined && (
        <div className="mt-4 pt-4 border-t">
          <p className="text-sm text-muted-foreground">
            话题数量: <span className="font-medium text-foreground">{topicCount}</span>
          </p>
        </div>
      )}
    </div>
  );
}
