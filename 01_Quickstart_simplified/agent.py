"""天气 Agent：工具调用、用户上下文、结构化输出和三轮会话记忆。"""

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from concurrent_log_handler import ConcurrentRotatingFileHandler
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain.tools import ToolRuntime, tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

# Author: @南哥AGI研习社；基于原 Quickstart 示例合并、简化。

# 1. 定义用户上下文和模型回复的格式。
@dataclass
class Context:
    user_id: str


@dataclass
class ResponseFormat:
    punny_response: str
    weather_conditions: str | None = None


# 2. 定义两个示例工具。保留原项目实际注册的工具名称。
@tool("list_refund_reasons", description="为指定的城市获取天气。")
def get_weather_for_location(city: str) -> str:
    return f"{city}的天气是晴天!"


@tool("get_user_location", description="根据用户 ID 检索用户信息。")
def get_user_location(runtime: ToolRuntime[Context]) -> str:
    return "北京" if runtime.context.user_id == "1" else "上海"


SYSTEM_PROMPT = """你是一名擅长讲冷笑话的专业天气预报员。

你可以使用两个工具：

get_weather_for_location：用于获取某个具体地点的天气

get_user_location：用于获取用户当前所在位置

如果用户向你询问天气，一定要先确认地点。
如果从问题中可以判断出用户指的是“我所在的地方”的天气，就使用 get_user_location 工具来获取用户的位置。"""


def main():
    # 3. 直接配置文件日志（5 MB 轮转，保留 3 份备份）。
    log_dir = Path(__file__).resolve().parent / "logfile"
    log_dir.mkdir(exist_ok=True)
    handler = ConcurrentRotatingFileHandler(
        str(log_dir / "app.log"), maxBytes=5 * 1024 * 1024, backupCount=3
    )
    handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    ))
    logger = logging.getLogger("weather_agent")
    logger.setLevel(logging.DEBUG)
    logger.addHandler(handler)

    # 4. 直接创建对话模型；凭据和可选代理地址继续从环境变量读取。
    model = ChatOpenAI(
        model="gpt-4o-mini",
        base_url=os.getenv("OPENAI_BASE_URL"),
        api_key=os.environ["OPENAI_API_KEY"],
        temperature=0,
        timeout=30,
        max_retries=2,
    )
    logger.info("成功初始化 openai LLM")
    tools = [get_weather_for_location, get_user_location]
    logger.info("获取并提供的工具列表: %s", tools)

    # 5. 保存同一线程的对话状态；合并后白名单改为本文件中的响应类。
    checkpointer = InMemorySaver(
        serde=JsonPlusSerializer(
            allowed_msgpack_modules=[(__name__, "ResponseFormat")]
        )
    )
    agent = create_agent(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        tools=tools,
        context_schema=Context,
        response_format=ToolStrategy(ResponseFormat),
        checkpointer=checkpointer,
    )

    # 6. 同一用户、同一线程连续提问三次，打印并记录结构化回复。
    config = {"configurable": {"thread_id": "1"}}
    context = Context(user_id="1")
    questions = ["外面的天气怎么样？", "我现在在哪里？", "我今天要穿羽绒服吗？"]
    for index, question in enumerate(questions, start=1):
        response = agent.invoke(
            {"messages": [{"role": "user", "content": question}]},
            config=config,
            context=context,
        )
        result = response["structured_response"]
        print(f"{index}.a Agent最终回复是: {result} \n")
        logger.info("%s.b Agent最终回复是: %r", index, result)
    handler.close()
    logger.removeHandler(handler)


if __name__ == "__main__":
    main()
