# 单文件天气 Agent

## 项目结构

```text
01_Quickstart_simplified/
├── agent.py           # 全部 Python 代码
├── requirements.txt   # 原项目依赖文件，内容保持不变
└── docs/
    └── notes.md       # 本文档
```

运行后会在本项目目录内生成 `logfile/app.log`，按 5 MB 轮转，保留 3 份备份。
本项目不复制原项目的 `.idea`、`.venv`、历史日志、截图和缓存。

## 运行

使用 Python 3.10 或更新版本，并安装依赖：

```bash
python -m pip install -r requirements.txt
```

配置 `OPENAI_API_KEY` 环境变量；如需兼容 OpenAI 的代理服务，另设
`OPENAI_BASE_URL`。在 PyCharm 中应把这两个变量设置到本项目的运行配置中。
不要把真实密钥写入源码或提交到版本库。

```bash
python agent.py
```

默认对话模型为 `gpt-4o-mini`，温度为 0，超时 30 秒，最大重试次数为 2。
未设置 `OPENAI_BASE_URL` 时使用 SDK 的默认地址。实际调用需要网络和有效凭据。

## agent.py 的步骤

1. **数据结构**：`Context` 保存 `user_id`；`ResponseFormat` 约定必填的
   `punny_response` 和可选的 `weather_conditions`。
2. **工具**：`get_weather_for_location(city)` 返回固定示例天气“某城市的天气是晴天!”；
   `get_user_location(runtime)` 从用户上下文取出 ID，`"1"` 对应北京，其余对应上海。
   这两个工具没有接入真实天气和定位服务。
3. **日志**：直接创建轮转日志处理器，记录初始化、工具列表和回复。
   日志目录以脚本位置为准，避免从其他工作目录启动时写到原项目。
4. **模型**：直接初始化 `ChatOpenAI`，从环境变量读取服务地址和密钥。
5. **Agent**：用 `create_agent` 组合模型、系统提示词、工具、用户上下文、
   `ToolStrategy(ResponseFormat)` 结构化输出与 `InMemorySaver` 会话记忆。
6. **三轮对话**：以 `user_id="1"`、`thread_id="1"` 依次询问
   “外面的天气怎么样？”、“我现在在哪里？”、“我今天要穿羽绒服吗？”，
   将每轮结构化回复打印到终端并写入日志。

相同线程的后续提问能读取之前的对话。记忆仅在本次进程中有效，重启脚本会清空。
回复由模型生成，具体措辞和工具调用顺序可能变化。

## 合并和简化范围

- 将原来的 `utils/models.py`、`utils/tools.py`、`utils/config.py`、
  `utils/llms.py`、`utils/logger.py` 与入口脚本合并为一个 `agent.py`。
- 删除配置类、日志单例、模型工厂、自定义异常和重复调用包装，直接使用基础 API。
- 删除从未参与 Agent 对话的 `OpenAIEmbeddings` 初始化。
- 将三段重复对话代码合并为一个循环，保留原问题、用户、线程、结构化输出和日志功能。
- 修正原来 `MAX_BYTES` 末尾逗号形成元组的问题，轮转阈值使用整数。
- 原天气工具的注册名为 `list_refund_reasons`，虽然与用途不符，本次保留这个名称及
  原系统提示词，避免改变模型可用的工具接口。
- 响应类移入本文件后，序列化白名单同步改为 `(__name__, "ResponseFormat")`，
  不再引用 `utils.models`，也不开放任意类型反序列化。
- 保留 `main()` 和入口判断，导入本文件不会自动联网或创建日志。

## 验证范围

使用原项目虚拟环境中的实际 LangChain 依赖进行离线验证：对比工具名称、描述、
参数和返回值，执行真实 Agent 图的工具调用、结构化输出、三轮记忆、线程隔离，
并检查以脚本方式执行时的响应序列化。模型回复使用测试替身，不消耗模型 API。
真实模型的端到端回复需要配置有效密钥后运行确认。
