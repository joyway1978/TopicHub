# TODOs

## 已完成 ✅

### Web Service 实现 (v0.2.0)
- [x] 实现 FileCache 文件缓存（带跨平台文件锁）
- [x] 实现 SQLiteQueue 异步任务队列
- [x] 实现 BrowserPool Playwright 浏览器连接池
- [x] 迁移模型到 SQLAlchemy ORM（Topic, Platform）
- [x] 重构 CLI 模块（Click 框架）
- [x] 实现 FastAPI 后端（topics, platforms, stats API）
- [x] 实现 APScheduler 定时任务调度
- [x] 创建 Next.js 14 前端（React Query + Tailwind CSS）
- [x] 添加 Docker 配置（docker-compose）
- [x] 创建 start.sh 启动脚本
- [x] 添加 Web 服务集成测试

### 代码改进
- [x] 将 print 诊断信息重定向到 stderr
- [x] 使用 dataclass 定义 HotTopic 类型
- [x] 使用 async context manager 管理 Playwright 资源
- [x] 添加简单重试机制
- [x] 提取错误消息为常量

### Topic Hub 重构
- [x] 创建 core/ 核心框架目录
- [x] 实现 HotTopic 和 FetchResult 数据模型
- [x] 实现 PlaywrightContext 浏览器上下文管理
- [x] 实现 AuthManager 认证管理
- [x] 实现 StorageManager 存储管理（JSON/CSV/SQLite）
- [x] 实现 BaseSpider 抽象基类
- [x] 实现 WeiboSpider 微博爬虫
- [x] 实现 XiaohongshuSpider 小红书爬虫
- [x] 实现平台自动发现机制
- [x] 实现 topic_hub.py 主入口
- [x] 新增 25+ 单元测试
- [x] 更新 README.md 文档

### 测试
- [x] 创建 tests/ 目录结构
- [x] 添加 pytest 配置 (pytest.ini)
- [x] 添加 test_spider.py（单元测试）
- [x] 添加 test_cli.py（命令行测试）
- [x] 添加 test_integration.py（集成测试）
- [x] 添加集成测试标记 (@pytest.mark.integration)

## 待办 📝

- [ ] 添加 CI 配置（GitHub Actions）- 需要仓库
- [ ] 添加代码覆盖率报告 - 运行 `pytest --cov`

### /plan-eng-review 2026-03-21 新增

- [ ] **TODO 1: 添加 Playwright 启动失败处理**
  - **What**: 当 Chromium 未安装时提供清晰的安装指引
  - **Why**: 首次使用常见失败场景，当前错误是原始 Python 堆栈
  - **Context**: 在 `core/context.py` PlaywrightContext 中捕获启动异常，转换为友好错误消息
  - **Blocked by**: 无

- [ ] **TODO 2: 添加边界情况单元测试**
  - **What**: 为所有平台 Spider 添加空数据、缺失字段的测试用例
  - **Why**: 提高测试覆盖率，验证鲁棒性，防止回归
  - **Context**: 当前测试只覆盖正常路径，需添加 `test_parse_empty_data`、`test_parse_missing_fields` 等
  - **Blocked by**: 无

## 工程审查记录

### 审查日期
2026-03-21

### 决议汇总
1. ✅ 添加完整的 pytest 测试框架（用户选择）
2. ✅ 保持现状（硬编码配置可接受）
3. ✅ 重定向诊断信息到 stderr
4. ✅ 提取错误消息为常量
5. ✅ 使用 dataclass 定义 HotTopic
6. ✅ 混合测试策略（mock + 可选集成）
7. ✅ 使用 async context manager
8. ✅ 添加简单 1 次重试

### NOT in scope（明确不做）
- 配置文件系统（YAML/JSON）- 过度工程化
- 复杂的指数退避重试 - 简单重试足够
- 插件/扩展系统 - 超出工具范围
- Docker 容器化 - 不必要

### 已修复问题 ✅
| 问题 | 修复方式 |
|------|----------|
| 网络超时问题 | 将 `networkidle` 改为 `domcontentloaded` 以更快完成页面加载 |

### Failure modes 测试覆盖
| 场景 | 状态 |
|------|------|
| 网络超时 | test_retry_exhausted |
| 页面结构变化 | 集成测试验证 |
| 反爬拦截 | 集成测试验证 |
| 文件权限错误 | test_save_to_json |
| JSON 序列化错误 | 已添加 try/except |
