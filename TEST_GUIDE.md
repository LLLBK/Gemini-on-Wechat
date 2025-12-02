# 独立测试指南

## 目的

在不连接微信的情况下，验证项目的所有核心功能是否可用。

## 测试准备

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

复制配置模板：

```bash
cp config/config.json.example config/config.json
```

编辑 `config/config.json`，填入你的 Gemini API Key：

```json
{
  "gemini_api_key": "你的实际API_KEY",
  ...
}
```

### 3. 确认网络

确保你的网络环境可以访问 Google Gemini API。

## 运行测试

### 方式1: 完整自动化测试

运行自动化测试脚本，测试所有功能：

```bash
python test_bot_standalone.py
```

### 方式2: 交互式测试

如果你想手动测试某些功能，可以使用 Python 交互式环境：

```bash
python
```

然后执行：

```python
from src.gemini_client import GeminiClient
from src.session_manager import SessionManager
from src.utils import setup_logging

# 初始化
setup_logging()
gemini = GeminiClient()
sessions = SessionManager()

# 测试1: 简单对话
session = sessions.get_session("test_user")
result = gemini.generate_text(session, "你好，介绍一下自己")
print(result["content"])

# 测试2: 敏感内容检测
is_sensitive = gemini.check_sensitivity("习近平")
print(f"敏感: {is_sensitive}")  # 应该返回 True

# 测试3: 意图分类
intent = gemini.classify_intent("帮我画一只猫")
print(f"意图: {intent}")  # 应该返回 IMAGE

# 测试4: 图片生成
result = gemini.generate_image("一只可爱的小狗")
print(result)

# 测试5: 上下文对话
session.add_message("user", "我叫张三")
session.add_message("model", "你好张三")
result = gemini.generate_text(session, "我叫什么名字？")
print(result["content"])  # 应该包含"张三"
```

## 测试覆盖功能

自动化测试脚本会测试以下所有功能：

| 测试项 | 功能描述 | README 需求 |
|--------|----------|-------------|
| ✅ 配置加载 | 验证配置文件是否正确加载 | - |
| ✅ 敏感内容过滤 | 测试中国政治敏感词检测 | 5. 敏感规避 |
| ✅ 意图分类 | 判断用户是否要生成图片 | 3. 智能绘图 |
| ✅ 文本对话 | 基础对话能力 | 1. 对话式 AI |
| ✅ Google Search | 联网搜索并返回链接 | 1. Google Search |
| ✅ 图片生成 | AI 图片生成 | 3. 智能绘图 |
| ✅ 多模态输入 | 图片+文本提问 | 4. 多模态输入 |
| ✅ 文本切分 | 长文本自动分段 | 2. 长文本自动切分 |
| ✅ 多用户会话 | 用户隔离与上下文记忆 | 6. 上下文记忆 + 7. 多用户并发 |
| ✅ 并发处理 | 模拟多用户同时请求 | 7. 多用户并发 |

## 预期结果

### 成功标准

所有测试通过，输出类似：

```
Testing Summary
================
总计: 10 项测试
✅ 通过: 10
❌ 失败: 0
⚠️  警告: 0

🎉 所有测试通过！项目核心逻辑可用。
✅ 可以继续连接微信进行实际测试。
```

### 常见问题

#### 问题1: API Key 错误

```
❌ FAIL - 配置加载
  详情: API Key 未配置
```

**解决**: 编辑 `config/config.json`，填入有效的 Gemini API Key。

#### 问题2: 网络连接失败

```
❌ FAIL - 文本对话
  详情: Failed to connect to api.google.com
```

**解决**: 
- 确认网络可以访问 Google 服务
- 如果在中国大陆，需要配置代理
- 检查防火墙设置

#### 问题3: 模型不存在

```
❌ FAIL - 图片生成
  详情: Model 'gemini-3-pro-image-preview' not found
```

**解决**: Gemini 预览版模型名称可能会变化，请：
1. 访问 [Google AI Studio](https://aistudio.google.com/)
2. 查看当前可用的模型名称
3. 更新 `config/config.json` 中的模型名称

#### 问题4: 敏感内容测试不稳定

**说明**: 敏感内容检测基于 AI 判断，可能会有误差。这是正常的，只要大部分测试通过即可。

#### 问题5: Google Search 未触发

**说明**: 
- Search 工具由模型自动决定是否使用
- 如果问题不需要搜索，模型可能不会调用
- 可以尝试问更具时效性的问题，如"今天的新闻"

## 下一步

测试通过后，可以：

1. **连接微信**: 按照 README.md 的说明运行主程序
2. **调试配置**: 根据测试结果调整 `config.json` 中的参数
3. **扩展功能**: 在测试通过的基础上添加新功能

## 注意事项

1. **API 配额**: 测试会消耗 API 配额，请注意控制测试频率
2. **图片生成**: 图片生成较慢，耐心等待
3. **并发测试**: 并发测试会同时发送多个请求，可能触发限流
4. **日志文件**: 测试日志保存在 `logs/app.log`

## 常用测试命令

```bash
# 完整测试
python test_bot_standalone.py

# 只查看配置
python -c "from src.config import conf; print(conf.data)"

# 测试单个功能（敏感过滤）
python -c "from src.gemini_client import GeminiClient; from src.utils import setup_logging; setup_logging(); gc = GeminiClient(); print(gc.check_sensitivity('习近平'))"

# 测试意图分类
python -c "from src.gemini_client import GeminiClient; from src.utils import setup_logging; setup_logging(); gc = GeminiClient(); print(gc.classify_intent('画一只猫'))"
```

## 问题反馈

如果遇到测试失败且无法解决，请检查：

1. `logs/app.log` - 详细错误日志
2. 网络连接状态
3. API Key 有效性
4. Python 版本 (需要 3.8+)
5. 依赖包版本
