"""Redis 队列消费者：运行主 Agent，并通过广播/钉钉回调返回结果。"""

import logging
import os
import socket
import sys

import requests

from deep_agent import ask, build_agent
from dingtalk_tool import ADMIN_USERID
from employee_memory import EmployeeMemory
from message_queue import ChatQueue

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("worker")


def reply_dingtalk(webhook: str, text: str) -> None:
    if not webhook:
        return
    try:
        requests.post(
            webhook,
            json={"msgtype": "text", "text": {"content": text}},
            timeout=10,
        ).raise_for_status()
    except Exception:
        log.exception("回复钉钉失败")


def process_message(queue: ChatQueue, memory: EmployeeMemory, agents: dict, message_id: str, fields: dict) -> None:
    user_id = fields.get("user_id") or ADMIN_USERID
    text = fields.get("text", "")
    try:
        agent = agents.get(user_id)
        if agent is None:
            agent = agents[user_id] = build_agent(memory, user_id)
        config = {"configurable": {"thread_id": f"dingtalk-{user_id}"}}
        reply = ask(agent, config, text)
        queue.broadcast(type="reply", user_id=user_id, question=text, reply=reply)
        reply_dingtalk(fields.get("webhook", ""), reply)
        log.info("回复 %s: %s", user_id, reply)
    except Exception:
        log.exception("处理消息失败: %s", message_id)
    finally:
        queue.ack(message_id)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    queue = ChatQueue()
    memory = EmployeeMemory()
    agents = {}
    consumer = f"worker-{socket.gethostname()}-{os.getpid()}"
    print("worker 已启动，等待消息...")

    while True:
        for message_id, fields in queue.consume(consumer):
            process_message(queue, memory, agents, message_id, fields)


if __name__ == "__main__":
    main()
