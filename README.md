# 微博热搜抓取工具

使用 Playwright 自动化浏览器抓取微博实时热搜榜单的 Python 工具。

## 功能特点

- 抓取微博实时热搜话题（排名、标题、热度值、链接）
- 支持导出为 JSON 或 CSV 格式
- 支持命令行参数控制显示数量
- 支持无头模式和可视化模式
- 内置错误处理和重试机制

## 安装依赖

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Chromium 浏览器（只需执行一次）
python3 -m playwright install chromium
```

## 使用方法

### 基本用法

```bash
# 直接显示热搜榜单
python weibo_hot_spider.py

# 只显示前10条
python weibo_hot_spider.py -n 10

# 保存为 JSON 文件
python weibo_hot_spider.py -o hot_topics.json

# 保存为 CSV 文件
python weibo_hot_spider.py -o hot_topics.csv

# 显示浏览器窗口（调试用）
python weibo_hot_spider.py --visible
```

### 命令行参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `-n, --number` | 显示前N条热搜 | `-n 20` |
| `-o, --output` | 输出文件路径 | `-o data.json` |
| `--visible` | 显示浏览器窗口 | `--visible` |

### 作为模块导入使用

```python
import asyncio
from weibo_hot_spider import WeiboHotSpider

async def main():
    spider = WeiboHotSpider()
    topics = await spider.fetch_hot_topics()

    for topic in topics[:10]:
        print(f"{topic['rank']}. {topic['title']} - {topic['hot_value']}")

asyncio.run(main())
```

## 输出示例

### 控制台输出

```
============================================================
🔥 微博实时热搜榜 (2024-01-15 14:30:25)
============================================================
🥇 话题一标题 - 123万热度
🥈 话题二标题 - 98万热度
🥉 话题三标题 - 87万热度
4. 话题四标题 - 76万热度
5. 话题五标题 - 65万热度
...
============================================================
共获取 50 条热搜话题
```

### JSON 输出格式

```json
{
  "fetch_time": "2024-01-15 14:30:25",
  "source": "https://s.weibo.com/top/summary",
  "count": 50,
  "topics": [
    {
      "rank": "1",
      "title": "话题标题",
      "url": "https://s.weibo.com/weibo?q=...",
      "hot_value": "123万热度"
    }
  ]
}
```

### CSV 输出格式

```csv
rank,title,hot_value,url
1,话题标题,123万热度,https://s.weibo.com/weibo?q=...
```

## 注意事项

1. **网络要求**：需要能够访问 https://s.weibo.com/top/summary
2. **反爬机制**：微博可能有反爬虫机制，如遇到失败可稍后重试
3. **频率限制**：建议每次调用间隔至少 30 秒
4. **浏览器安装**：首次使用需要安装 Chromium 浏览器（约 100MB）

## 测试

项目包含完整的 pytest 测试套件：

```bash
# 运行所有单元测试
python -m pytest tests/ -v

# 运行单元测试（跳过集成测试）
python -m pytest tests/ -v -m "not integration"

# 生成代码覆盖率报告
python -m pytest tests/ -m "not integration" --cov=weibo_hot_spider
```

### 测试结构

- `test_spider.py` - 单元测试（数据类、保存功能、打印功能）
- `test_cli.py` - 命令行参数测试
- `test_integration.py` - 集成测试（需要网络连接）

## 错误排查

### 提示 "未安装 Playwright"

```bash
pip install playwright
python3 -m playwright install chromium
```

### 抓取失败/超时

- 检查网络连接是否正常
- 检查是否可以访问微博热搜页面
- 尝试使用 `--visible` 参数查看浏览器行为
- 稍后重试（可能被反爬机制限制）

### 测试失败

确保已安装所有依赖：
```bash
pip install -r requirements.txt
pip install pytest pytest-asyncio pytest-cov
```

## 项目结构

```
.
├── weibo_hot_spider.py    # 主程序
├── requirements.txt       # 依赖列表
├── README.md             # 使用说明
├── pytest.ini            # pytest 配置文件
├── TODOS.md              # 待办事项
└── tests/                # 测试目录
    ├── test_spider.py    # 单元测试
    ├── test_cli.py       # 命令行测试
    └── test_integration.py # 集成测试
```

## 免责声明

本工具仅供学习研究使用，请勿用于商业用途或高频抓取。请遵守微博的相关使用条款和 robots.txt 规定。
