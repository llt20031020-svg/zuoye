"""DeepAgent 主入口：用自然语言调用钉钉接口，并使用员工长期记忆。"""

import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from deepagents import create_deep_agent
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver

from dingtalk_tool import ADMIN_USERID, dingtalk_api
from employee_memory import EmployeeMemory, build_memory_tool

BASE_PROMPT = f"""
你是钉钉办公助手，用中文简洁回答。
你可以使用两个工具：
- dingtalk_api：查询或操作钉钉待办、公告。params 只放业务参数，accessToken 等会自动处理。
- employee_memory：读写当前员工的长期记忆。

使用长期记忆的规则：
1. 用户说“记住……”，或提供姓名、部门、职位、偏好等长期信息时，调用 employee_memory 的 remember 或 save_profile。
2. 用户询问以前说过的信息时，调用 recall 或 get_profile，不要编造记忆里没有的内容。
3. 记忆可能过时，以用户最新说法为准。

钉钉操作默认使用管理员 userId：{ADMIN_USERID}。
如果工具返回 error 或 errcode 非 0，请把原因告诉用户。
"""


def build_system_prompt(memory: EmployeeMemory, user_id: str) -> str:
    snapshot = memory.snapshot(user_id)
    profile = json.dumps(snapshot["profile"], ensure_ascii=False) if snapshot["profile"] else "（暂无）"
    recent = "\n".join(f"- {item['content']}" for item in snapshot["recent"]) or "（暂无）"
    return (
        BASE_PROMPT
        + f"\n当前聊天用户 userId：{user_id}\n"
        + f"已知员工档案：{profile}\n"
        + f"最近记忆：\n{recent}\n"
    )


def build_agent(memory: EmployeeMemory, user_id: str):
    model = ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "qwen3:4b"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        temperature=0,
        reasoning=False,
    )
    return create_deep_agent(
        model=model,
        tools=[dingtalk_api, build_memory_tool(memory, user_id)],
        system_prompt=build_system_prompt(memory, user_id),
        checkpointer=InMemorySaver(),
    )


def ask(agent, config, question: str) -> str:
    result = agent.invoke({"messages": [{"role": "user", "content": question}]}, config)
    text = result["messages"][-1].content
    if not isinstance(text, str):
        text = str(text)
    return text.rsplit("</think>", 1)[-1].strip()


def main():
    memory = EmployeeMemory()
    user_id = os.getenv("CHAT_USER_ID", ADMIN_USERID)

    args = sys.argv[1:]
    if args[:1] == ["--user"]:
        if len(args) < 2:
            raise SystemExit("用法: deep_agent.py [--user USER_ID] [问题]")
        user_id = args[1]
        args = args[2:]

    agent = build_agent(memory, user_id)
    config = {"configurable": {"thread_id": f"dingtalk-{user_id}"}}

    if args:
        print(ask(agent, config, " ".join(args)))
        return

    print(f"DeepAgent 已启动（userId={user_id}），输入 exit 退出。")
    while True:
        question = input("\n你: ").strip()
        if question.lower() in {"exit", "quit", "q"}:
            break
        if question:
            print("助手:", ask(agent, config, question))


if __name__ == "__main__":
    main()
