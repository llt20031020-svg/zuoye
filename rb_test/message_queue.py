"""Redis Streams 任务队列 + Pub/Sub 广播。"""

import json
import os
from collections.abc import Iterator

import redis


class ChatQueue:
    def __init__(self, client=None, stream: str | None = None, group: str | None = None):
        self.redis = client or redis.Redis.from_url(
            os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0"),
            decode_responses=True,
        )
        self.stream = stream or os.getenv("CHAT_STREAM", "chat:inbox")
        self.group = group or os.getenv("CHAT_GROUP", "chat-workers")
        self.events = os.getenv("CHAT_EVENTS", "chat:events")
        self._ensure_group()

    def _ensure_group(self) -> None:
        try:
            self.redis.xgroup_create(self.stream, self.group, id="0", mkstream=True)
        except redis.ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    def push(self, user_id: str, text: str, webhook: str = "") -> str:
        fields = {"user_id": user_id, "text": text}
        if webhook:
            fields["webhook"] = webhook
        return self.redis.xadd(self.stream, fields)

    def consume(self, consumer: str, block_ms: int = 5000) -> Iterator[tuple[str, dict]]:
        messages = self.redis.xreadgroup(
            self.group,
            consumer,
            {self.stream: ">"},
            count=1,
            block=block_ms,
        )
        for _, entries in messages:
            for message_id, fields in entries:
                yield message_id, fields

    def ack(self, message_id: str) -> None:
        self.redis.xack(self.stream, self.group, message_id)

    def broadcast(self, **payload) -> None:
        self.redis.publish(self.events, json.dumps(payload, ensure_ascii=False))

    def listen(self) -> Iterator[dict]:
        pubsub = self.redis.pubsub(ignore_subscribe_messages=True)
        pubsub.subscribe(self.events)
        for message in pubsub.listen():
            yield json.loads(message["data"])
