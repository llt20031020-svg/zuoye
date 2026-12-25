import argparse
import logging
import os

import dingtalk_stream
from dingtalk_stream import AckMessage
from dotenv import load_dotenv

from message_queue import ChatQueue

load_dotenv()
DINGDING_ID = os.getenv("DINGDING_ID")
DINGDING_SECRET = os.getenv("DINGDING_SECRET")


def setup_logger():
    logger = logging.getLogger()
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter('%(asctime)s %(name)-8s %(levelname)-8s %(message)s [%(filename)s:%(lineno)d]')
    )
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger


def define_options():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--client_id', default=DINGDING_ID, dest='client_id',
        help='app_key or suite_key from https://open-dev.digntalk.com'
    )
    parser.add_argument(
        '--client_secret', default=DINGDING_SECRET, dest='client_secret',
        help='app_secret or suite_secret from https://open-dev.digntalk.com'
    )
    return parser.parse_args()


class QueueChatbotHandler(dingtalk_stream.ChatbotHandler):
    def __init__(self, queue: ChatQueue, logger: logging.Logger | None = None):
        super().__init__()
        self.queue = queue
        if logger:
            self.logger = logger

    async def process(self, callback: dingtalk_stream.CallbackMessage):
        incoming_message = dingtalk_stream.ChatbotMessage.from_dict(callback.data)
        if not incoming_message.text:
            return AckMessage.STATUS_OK, 'OK'

        text = incoming_message.text.content.strip()
        user_id = incoming_message.sender_staff_id
        self.queue.push(user_id, text, incoming_message.session_webhook or "")
        return AckMessage.STATUS_OK, 'OK'


def main():
    logger = setup_logger()
    options = define_options()
    queue = ChatQueue()

    credential = dingtalk_stream.Credential(options.client_id, options.client_secret)
    client = dingtalk_stream.DingTalkStreamClient(credential)
    client.register_callback_handler(
        dingtalk_stream.chatbot.ChatbotMessage.TOPIC,
        QueueChatbotHandler(queue, logger),
    )
    client.start_forever()


if __name__ == '__main__':
    main()
