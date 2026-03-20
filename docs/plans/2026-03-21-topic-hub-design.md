# Topic Hub 设计方案

**日期**: 2026-03-21
**目标**: 重构微博热搜爬虫为多平台热搜聚合器，支持微博、小红书等平台
**文件名**: `topic_hub.py`

---

## 1. 核心架构

采用**策略模式 + 插件化架构**，实现可扩展的平台支持。

```
topic_hub.py              # 主入口（CLI）
├── core/                 # 核心框架
│   ├── __init__.py
│   ├── base.py           # BaseSpider 抽象基类
│   ├── models.py         # 数据模型（HotTopic等）
│   ├── storage.py        # 存储管理（文件 + SQLite）
│   ├── auth.py           # 认证管理（Cookie持久化）
│   └── context.py        # Playwright上下文管理
├── platforms/            # 平台实现（可插拔）
│   ├── __init__.py
│   ├── weibo.py          # 微博热搜
│   └── xiaohongshu.py    # 小红书热搜
├── config.yaml           # 配置文件（可选）
└── data/                 # 数据目录
    ├── topics.db         # SQLite数据库
    └── cookies/          # 登录凭证存储
        └── xiaohongshu.json
```

### 1.1 设计原则

- **开闭原则**: 添加新平台只需新增文件，不改动核心代码
- **单一职责**: 每个平台独立负责抓取逻辑
- **依赖注入**: 认证、存储作为可注入组件

---

## 2. 数据模型

### 2.1 统一数据模型

```python
@dataclass
class HotTopic:
    """热搜话题统一数据模型"""

    id: str                     # 全局唯一ID: "{platform}_{original_id}"
    platform: str               # 平台标识: "weibo" | "xiaohongshu"
    rank: Optional[int]         # 排名（小红书可能没有明确排名）
    title: str                  # 话题标题
    hot_value: Optional[str]    # 热度值（原始字符串，如"123万热度"）
    url: Optional[str]          # 详情页链接
    category: Optional[str]     # 分类标签（小红书特有）
    created_at: datetime        # 抓取时间
    extra: Dict[str, Any]       # 平台特有扩展字段（JSON存储）
```

### 2.2 字段映射示例

| 字段 | 微博 | 小红书 |
|------|------|--------|
| id | weibo_排名 | xiaohongshu_笔记ID |
| platform | "weibo" | "xiaohongshu" |
| rank | 1-50 | None |
| title | 话题标题 | 笔记标题 |
| hot_value | "123万热度" | "10.2万赞" |
| category | None | "美妆"/"美食"等 |
| extra | {} | {"author": "xxx", "likes": 102000} |

---

## 3. 核心模块设计

### 3.1 BaseSpider 抽象基类

```python
class BaseSpider(ABC):
    """爬虫基类 - 所有平台必须实现"""

    # 类属性
    name: str                   # 平台标识，如 "weibo"
    display_name: str           # 显示名称，如 "微博"
    requires_login: bool = False
    default_url: str            # 默认抓取URL

    def __init__(
        self,
        headless: bool = True,
        timeout: int = 60000,
        max_retries: int = 1
    ):
        self.headless = headless
        self.timeout = timeout
        self.max_retries = max_retries
        self.auth = AuthManager(self.name) if self.requires_login else None

    @abstractmethod
    async def extract(self, page: Page) -> List[Dict]:
        """从页面提取原始数据"""
        pass

    @abstractmethod
    def parse(self, raw_items: List[Dict]) -> List[HotTopic]:
        """解析为统一数据模型"""
        pass

    async def login(self, context) -> bool:
        """处理登录（需要登录的平台重写）"""
        if self.auth:
            return await self.auth.ensure_login(context)
        return True

    async def fetch(self) -> List[HotTopic]:
        """完整抓取流程"""
        # 1. 创建浏览器上下文
        # 2. 确保登录（如果需要）
        # 3. 访问页面并提取数据
        # 4. 解析并返回
        pass
```

### 3.2 认证管理（AuthManager）

**小红书登录流程**:

```
┌─────────────┐    无Cookie    ┌──────────────┐
│ 启动抓取    │ ────────────▶ │ 弹出浏览器    │
│             │               │ 用户手动登录  │
└─────────────┘               └──────────────┘
       │                            │
       │       登录成功             ▼
       │ ◀──────────────────  保存Cookie
       │
       ▼
┌─────────────┐    Cookie无效   ┌──────────────┐
│ 使用Cookie   │ ─────────────▶ │ 删除过期凭证  │
│ 无头模式抓取 │                │ 重新弹出浏览器│
└─────────────┘                └──────────────┘
```

**关键实现**:
- Cookie 存储路径: `data/cookies/{platform}.json`
- 自动检测登录态: 访问页面检查是否跳转登录页
- 支持手动触发重新登录: `--relogin` 参数

### 3.3 存储管理（StorageManager）

支持多种输出方式:

| 方式 | 命令行参数 | 说明 |
|------|-----------|------|
| 控制台 | 默认 | 格式化打印，支持 `-n` 限制数量 |
| JSON 文件 | `-o file.json` | 保存为JSON格式 |
| CSV 文件 | `-o file.csv` | 保存为CSV格式 |
| SQLite | `--db` | 保存到数据库，支持历史查询 |

**SQLite表结构**:

```sql
-- 热搜数据表
CREATE TABLE IF NOT EXISTS topics (
    id TEXT PRIMARY KEY,
    platform TEXT NOT NULL,
    rank INTEGER,
    title TEXT NOT NULL,
    hot_value TEXT,
    url TEXT,
    category TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    extra TEXT  -- JSON格式
);

-- 索引
CREATE INDEX idx_platform_time ON topics(platform, created_at);
CREATE INDEX idx_created_at ON topics(created_at);
```

---

## 4. 命令行接口

### 4.1 基础用法

```bash
# 抓取单个平台
python topic_hub.py weibo
python topic_hub.py xiaohongshu

# 同时抓取多个平台
python topic_hub.py weibo xiaohongshu

# 限制数量
python topic_hub.py weibo -n 10

# 保存到文件
python topic_hub.py weibo -o topics.json
python topic_hub.py weibo -o topics.csv

# 保存到数据库
python topic_hub.py weibo --db
```

### 4.2 高级用法

```bash
# 使用配置文件
python topic_hub.py --config config.yaml

# 查看历史数据
python topic_hub.py --history weibo --limit 50

# 对比最近两次抓取
python topic_hub.py --compare weibo

# 强制重新登录（小红书）
python topic_hub.py xiaohongshu --relogin

# 显示浏览器窗口（调试用）
python topic_hub.py weibo --visible
```

### 4.3 配置文件（config.yaml）

```yaml
# 默认抓取的平台列表
platforms:
  - weibo
  - xiaohongshu

# 全局设置
global:
  headless: true
  timeout: 60000
  max_retries: 1
  db_path: "data/topics.db"

# 平台特定配置
platforms_config:
  weibo:
    timeout: 30000
    url: "https://s.weibo.com/top/summary"

  xiaohongshu:
    requires_login: true
    timeout: 90000
    login_timeout: 120000
    url: "https://www.xiaohongshu.com/explore"
```

---

## 5. 平台实现

### 5.1 微博（WeiboSpider）

**特性**:
- 无需登录
- URL: `https://s.weibo.com/top/summary`
- 选择器: `#pl_top_realtimehot tbody tr`

**数据提取**:
```javascript
// 页面内执行
const rows = document.querySelectorAll('#pl_top_realtimehot tbody tr');
// 提取 rank, title, url, hot_value
```

### 5.2 小红书（XiaohongshuSpider）

**特性**:
- 需要登录
- 登录后保存Cookie
- Cookie过期自动重新登录

**登录流程**:
1. 检测Cookie文件是否存在
2. 尝试加载Cookie并验证有效性
3. 无效则弹出浏览器窗口（非headless）
4. 用户手动扫码/密码登录
5. 登录成功后保存Cookie
6. 后续使用Cookie无头模式抓取

---

## 6. 扩展性设计

### 6.1 添加新平台

添加新平台只需3步:

1. 在 `platforms/` 目录新建文件，如 `douyin.py`
2. 继承 `BaseSpider`，实现必要方法
3. 自动注册（通过导入时注册或文件扫描）

**示例代码**:

```python
# platforms/douyin.py
from core.base import BaseSpider
from core.models import HotTopic

class DouyinSpider(BaseSpider):
    name = "douyin"
    display_name = "抖音"
    requires_login = False
    default_url = "https://www.douyin.com/..."

    async def extract(self, page):
        # 提取原始数据
        pass

    def parse(self, raw_items):
        # 解析为HotTopic
        pass

# 自动注册
SPIDER_CLASS = DouyinSpider
```

### 6.2 自动发现机制

```python
def discover_spiders() -> Dict[str, Type[BaseSpider]]:
    """自动发现所有平台实现"""
    spiders = {}
    platforms_dir = Path(__file__).parent / "platforms"

    for file in platforms_dir.glob("*.py"):
        if file.name.startswith("_"):
            continue
        # 动态导入并获取 SPIDER_CLASS
        module = import_module(f"platforms.{file.stem}")
        if hasattr(module, "SPIDER_CLASS"):
            spider_class = module.SPIDER_CLASS
            spiders[spider_class.name] = spider_class

    return spiders
```

---

## 7. 测试策略

### 7.1 单元测试

- `core/` 模块的单元测试（mock Playwright）
- 数据模型测试
- 存储管理测试

### 7.2 集成测试

- 各平台抓取测试（标记 `@pytest.mark.integration`）
- 认证流程测试
- 存储流程测试

### 7.3 测试标记

```python
# 运行单元测试
pytest tests/ -m "not integration"

# 运行所有测试
pytest tests/

# 仅测试微博
pytest tests/ -k weibo
```

---

## 8. 迁移计划

### 8.1 文件迁移

| 原文件 | 新位置 | 处理方式 |
|--------|--------|----------|
| weibo_hot_spider.py | topic_hub.py | 重构主入口 |
| - | core/base.py | 新增基类 |
| - | core/models.py | 提取数据模型 |
| - | platforms/weibo.py | 迁移微博逻辑 |
| - | platforms/xiaohongshu.py | 新增 |
| tests/ | tests/ | 更新测试结构 |

### 8.2 向后兼容

- 保留原有命令行参数支持
- README.md 更新使用说明
- 旧命令映射到新命令（可选）

---

## 9. 风险控制

| 风险 | 应对措施 |
|------|----------|
| 小红书反爬升级 | 增加随机延迟、User-Agent轮换 |
| Cookie频繁过期 | 监控登录态，提前提醒用户 |
| 平台页面改版 | 每个平台独立维护，不影响其他平台 |
| 数据量过大 | SQLite + 定期清理/归档 |

---

## 10. 验收标准

- [ ] 微博抓取正常工作（与重构前一致）
- [ ] 小红书抓取支持登录态管理
- [ ] 统一数据模型工作正常
- [ ] SQLite存储工作正常
- [ ] 命令行支持多平台同时抓取
- [ ] 配置文件功能正常
- [ ] 所有单元测试通过
- [ ] 新增平台扩展文档完成

---

**下一步**: 开始实施重构，创建文件结构和核心模块。
