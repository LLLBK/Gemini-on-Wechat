# Gemini-on-Wechat

这是一个基于 Google Gemini 模型构建的微信聊天机器人项目。它支持在微信中与 Gemini 进行多模态对话，具备联网搜索、图片生成、敏感内容过滤等高级功能。

## 项目架构

本项目采用模块化设计，主要包含以下组件：

1.  **WeChat Client (WCF)**: 使用 `wcferry` 连接微信，负责消息的接收和发送。
2.  **Dispatcher (Bot)**: 消息分发核心，使用线程池并行处理消息（支持10个并发）。
3.  **Session Manager**: 管理用户会话上下文（Context）和多模态输入缓冲区（Buffer）。
4.  **Gemini Client**: 封装 Google GenAI SDK，处理模型调用、工具使用（Google Search）和参数配置。
5.  **Safety Filter**: 使用 `gemini-2.5-flash` 模型对用户输入进行敏感内容（中国政治相关）检测。

## 核心逻辑

1.  **消息接收**: 监听微信消息，过滤掉自己发送的消息。
2.  **命令处理**: 识别“清空对话”指令，重置用户上下文。
3.  **敏感过滤**: 调用 Safety Model 判断内容是否敏感，敏感则拒绝回复。
4.  **意图识别**:
    *   如果缓冲区有图片/文件 -> 判定为多模态对话。
    *   如果缓冲区为空 -> 调用模型判断用户意图是“生成图片”还是“文本对话”。
5.  **模型调用**:
    *   **文本/多模态**: 调用 `gemini-3-pro-preview`，支持 Google Search 工具（自动附带链接）。
    *   **图片生成**: 调用 `gemini-3-pro-image-preview` 生成图片并发送。
6.  **结果发送**: 将结果回传给微信，长文本自动切分为多条消息。

## 功能特性

1.  **Google Search**: 支持联网搜索，并在回复末尾附上参考链接。
2.  **长文本自动切分**: 超过 5000 中文字符或 10000 英文字符自动分段发送。
3.  **智能绘图**: 自动判断用户是否需要生成图片，并调用专用模型。
4.  **多模态输入**: 支持发送图片/文件后附带文字进行提问（如“分析这张图”）。
5.  **敏感规避**: 内置政治敏感内容检测机制。
6.  **上下文记忆**: 支持连续对话，可随时清空。
7.  **多用户并发**: 支持多用户同时对话，互不干扰。
8.  **高性能**: 默认高思考等级 (Thinking Level High) 和高分辨率绘图。

## 使用方法

### 1. 环境准备

*   操作系统: Windows (推荐，用于运行微信) 或 Mac (需确保 wcferry 可用)。
*   Python 3.8+
*   微信 PC 客户端

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

注意：你需要确保 `wcferry` 能够正常运行。

### 3. 配置项目

复制配置文件模板并填入 API Key：

```bash
cp config/config.json.example config/config.json
```

编辑 `config/config.json`，填入你的 `gemini_api_key`。你可以根据需要调整模型参数。

### 4. 运行

确保微信已登录，然后运行：

```bash
python -m src.main
```

## 注意事项

*   **API Key**: 请妥善保管你的 API Key，不要上传到公开仓库。`config.json` 已被添加到 `.gitignore`。
*   **网络环境**: 确保你的网络环境可以访问 Google Gemini API。
*   **模型名称**: 默认配置使用了 `gemini-3-pro-preview` 等预览版模型，如遇 API 变更，请在配置文件中修改模型名称。

## 目录结构

*   `src/`: 源代码
*   `config/`: 配置文件
*   `logs/`: 运行日志和临时文件
