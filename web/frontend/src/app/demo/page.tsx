'use client';

import { TopicList } from '@/components/TopicList';
import type { Topic } from '@/lib/api';

// Mock data for design verification
const mockTopics: Topic[] = [
  {
    id: 'weibo_1',
    rank: 1,
    title: '这是排名第一的热门话题，带有一个很长的标题来测试截断效果',
    hot_value: '1250万热度',
    platform: '微博',
    url: 'https://s.weibo.com/weibo?q=test1',
    category: '社会',
    created_at: new Date().toISOString(),
  },
  {
    id: 'weibo_2',
    rank: 2,
    title: '排名第二的话题，热度也很高',
    hot_value: '890万热度',
    platform: '微博',
    url: 'https://s.weibo.com/weibo?q=test2',
    category: '娱乐',
    created_at: new Date(Date.now() - 5 * 60000).toISOString(),
  },
  {
    id: 'weibo_3',
    rank: 3,
    title: '第三名话题',
    hot_value: '567万热度',
    platform: '微博',
    url: 'https://s.weibo.com/weibo?q=test3',
    category: '科技',
    created_at: new Date(Date.now() - 15 * 60000).toISOString(),
  },
  {
    id: 'xiaohongshu_1',
    rank: 4,
    title: '小红书热门话题示例',
    hot_value: '234万热度',
    platform: '小红书',
    url: 'https://www.xiaohongshu.com/search?keyword=test4',
    category: '生活',
    created_at: new Date(Date.now() - 30 * 60000).toISOString(),
  },
  {
    id: 'bilibili_1',
    rank: 5,
    title: 'B站热门视频话题',
    hot_value: '123万热度',
    platform: 'B站',
    url: 'https://search.bilibili.com/all?keyword=test5',
    category: '动漫',
    created_at: new Date(Date.now() - 60 * 60000).toISOString(),
  },
  {
    id: 'baidu_1',
    rank: 6,
    title: '百度热搜话题示例',
    hot_value: '89万热度',
    platform: '百度',
    url: 'https://www.baidu.com/s?wd=test6',
    category: '新闻',
    created_at: new Date(Date.now() - 2 * 3600000).toISOString(),
  },
  {
    id: 'github_1',
    rank: 7,
    title: 'GitHub Trending 项目',
    hot_value: '45678',
    platform: 'GitHub',
    url: 'https://github.com/trending',
    category: '开发',
    created_at: new Date(Date.now() - 3 * 3600000).toISOString(),
  },
  {
    id: 'hackernews_1',
    rank: 8,
    title: 'Hacker News 热门讨论',
    hot_value: '1234',
    platform: 'Hacker News',
    url: 'https://news.ycombinator.com/item?id=test8',
    category: '科技',
    created_at: new Date(Date.now() - 5 * 3600000).toISOString(),
  },
];

export default function DemoPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">设计预览</h1>
          <p className="text-foreground-secondary mt-1">
            使用模拟数据展示完整设计效果
          </p>
        </div>
      </div>

      <TopicList topics={mockTopics} />

      {/* Design Spec Reference */}
      <div className="mt-8 p-6 bg-surface rounded-lg border border-border">
        <h2 className="text-lg font-semibold mb-4">设计规范参考</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <div>
            <p className="text-foreground-muted mb-2">排名样式</p>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <span className="rank rank-top rank-1 w-8 h-8 flex items-center justify-center text-sm font-bold">1</span>
                <span className="text-tiny">第1名 (金色)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="rank rank-top rank-2 w-8 h-8 flex items-center justify-center text-sm font-bold">2</span>
                <span className="text-tiny">第2名 (银色)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="rank rank-top rank-3 w-8 h-8 flex items-center justify-center text-sm font-bold">3</span>
                <span className="text-tiny">第3名 (铜色)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="rank w-8 h-8 flex items-center justify-center text-sm">4</span>
                <span className="text-tiny">普通排名</span>
              </div>
            </div>
          </div>
          <div>
            <p className="text-foreground-muted mb-2">热力条</p>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <div className="heat-bar heat-high w-16">
                  <div className="heat-visual" />
                </div>
                <span className="text-tiny">高热度 (&gt;1000万)</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="heat-bar heat-medium w-16">
                  <div className="heat-visual" />
                </div>
                <span className="text-tiny">中热度 (100-1000万)</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="heat-bar heat-low w-16">
                  <div className="heat-visual" />
                </div>
                <span className="text-tiny">低热度 (&lt;100万)</span>
              </div>
            </div>
          </div>
          <div>
            <p className="text-foreground-muted mb-2">平台徽章</p>
            <div className="space-y-2">
              <span className="platform-badge">微博</span>
              <span className="platform-badge">小红书</span>
              <span className="platform-badge">B站</span>
              <span className="platform-badge">百度</span>
            </div>
          </div>
          <div>
            <p className="text-foreground-muted mb-2">颜色系统</p>
            <div className="space-y-1 text-tiny">
              <div className="flex items-center gap-2">
                <div className="w-4 h-4 rounded bg-[#0F172A] border border-border" />
                <span>Background #0F172A</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-4 h-4 rounded bg-[#1E293B] border border-border" />
                <span>Surface #1E293B</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-4 h-4 rounded bg-[#4F46E5]" />
                <span>Primary #4F46E5</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
