"""把 union_acctoken.py 的钉钉接口收拢成一个 LangChain 工具。

主 Agent 只看到一个 dingtalk_api 工具；
accessToken、unionId、operationUserid 由这里自动获取并缓存。
"""

import inspect
import json
import os
import time
from enum import StrEnum
from typing import Any

import requests
from dotenv import load_dotenv
from langchain_core.tools import tool

import union_acctoken

load_dotenv()

ADMIN_USERID = os.getenv("DINGDING_ADMIN_USERID", "400039432426094161")


class Action(StrEnum):
    list_todos = "list_todos"
    create_todo = "create_todo"
    delete_todo = "delete_todo"
    update_todo = "update_todo"
    update_todo_status = "update_todo_status"
    create_todo_card_type = "create_todo_card_type"
    list_announcements = "list_announcements"
    create_announcement = "create_announcement"
    delete_announcement = "delete_announcement"
    update_announcement = "update_announcement"
    get_announcement = "get_announcement"
    get_unionid = "get_unionid"


ACTIONS = {
    Action.list_todos: "chek_task_list",
    Action.create_todo: "creat_task",
    Action.delete_todo: "delet_task",
    Action.update_todo: "update_task",
    Action.update_todo_status: "update_personStatus",
    Action.create_todo_card_type: "creat_card_type",
    Action.list_announcements: "get_blackboard_list",
    Action.create_announcement: "creat_blackboard",
    Action.delete_announcement: "delete_blackboard",
    Action.update_announcement: "update_blackboard",
    Action.get_announcement: "get_blackboard",
    Action.get_unionid: "get_unid",
}

_token = ""
_token_expires_at = 0.0
_union_id = ""


def _access_token() -> str:
    global _token, _token_expires_at
    if not _token or time.time() >= _token_expires_at:
        data = union_acctoken.get_acctoken()
        token = data.get("accessToken")
        if not token:
            raise RuntimeError(f"获取 accessToken 失败: {data}")
        _token = token
        _token_expires_at = time.time() + int(data.get("expireIn", 7200)) - 300
    return _token


def _current_union_id() -> str:
    global _union_id
    if not _union_id:
        data = union_acctoken.get_unid(ADMIN_USERID, _access_token())
        union_id = (data.get("result") or {}).get("unionid")
        if not union_id:
            raise RuntimeError(f"获取 unionId 失败: {data}")
        _union_id = union_id
    return _union_id


def _param(name: str, params: dict[str, Any], default: Any = inspect.Parameter.empty) -> Any:
    if name in params:
        return params[name]
    if name == "accessToken":
        return _access_token()
    if name == "unionId":
        return _current_union_id()
    if name in {"operationUserid", "userid"}:
        return ADMIN_USERID
    if default is not inspect.Parameter.empty:
        return default
    raise ValueError(f"缺少参数: {name}")


def _invoke(action: Action, params: dict[str, Any]) -> Any:
    func = getattr(union_acctoken, ACTIONS[action])
    signature = inspect.signature(func)
    unknown = set(params) - set(signature.parameters)
    if unknown:
        raise ValueError(f"{action} 不支持参数: {', '.join(sorted(unknown))}")
    kwargs = {
        name: _param(name, params, parameter.default)
        for name, parameter in signature.parameters.items()
    }
    return func(**kwargs)


def _serialize(value: Any) -> str:
    if isinstance(value, requests.Response):
        try:
            body = value.json()
        except ValueError:
            body = value.text
        value = {"status": value.status_code, "data": body}
    return json.dumps(value, ensure_ascii=False, default=str)


@tool
def dingtalk_api(action: Action, params: dict[str, Any] | None = None) -> str:
    """调用钉钉办公接口。

    params 只传业务参数：
    - delete_todo / update_todo / update_todo_status：{"taskId": "..."}
    - get_announcement / delete_announcement / update_announcement：{"blackboardId": "..."}
    - get_unionid：{"userid": "..."}（可选，默认管理员）
    - 其他 action 不需要参数。

    accessToken、unionId、operationUserid 会自动处理。
    """
    try:
        return _serialize(_invoke(action, params or {}))
    except Exception as exc:
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)
