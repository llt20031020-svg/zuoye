import requests
from dotenv import load_dotenv
import os
import uuid
import json

load_dotenv()

UNION_APP_ID = os.getenv("DINGDING_ID")
UNION_APP_SECRET = os.getenv("DINGDING_SECRET")


def get_acctoken():
    
    url = "https://api.dingtalk.com/v1.0/oauth2/accessToken"
    
    header = {
       "Content-Type":"application/json"
    }
    
    json_data = {
        "appKey" : UNION_APP_ID,
        "appSecret" : UNION_APP_SECRET
    }
    
    
    return requests.post(url=url, json=json_data, headers=header).json()


def get_unid(userid,accessToken):

    url = "https://oapi.dingtalk.com/topapi/v2/user/get"

    header = {
        "Content-Type":"application/x-www-form-urlencoded;charset=utf-8"
        
    }

    data = {
        "userid":userid,
        "access_token":accessToken
    }

    return requests.post(url=url,data=data,headers=header).json()

    """
    -----------------------待办-------------------------------
    """

def creat_task(unionId,accessToken):
    
    url = f"https://api.dingtalk.com/v1.0/todo/users/{unionId}/tasks"
    
    header = {
        "x-acs-dingtalk-access-token":accessToken,
        "Content-Type":"application/json"
    }
    
    data = {
        "subject" : "接入钉钉待办",
        "description" : "应用可以调用该接口发起一个钉钉待办任务",
        "detailUrl" : {
        "appUrl" : "https://www.dingtalk.com",
        "pcUrl" : "https://www.dingtalk.com"
        }
    }
    res = requests.post(url=url,headers=header,json=data)

    return res


def delet_task(unionId, taskId, accessToken):
    url = f"https://api.dingtalk.com/v1.0/todo/users/{unionId}/tasks/{taskId}"

    header = {
        "x-acs-dingtalk-access-token": accessToken,
        "Content-Type": "application/json"
    }

    return requests.delete(url=url, headers=header)


def update_task(unionId, taskId, accessToken):
    url = f"https://api.dingtalk.com/v1.0/todo/users/{unionId}/tasks/{taskId}"

    header = {
        "x-acs-dingtalk-access-token": accessToken,
        "Content-Type": "application/json"
    }

    data = {
        "subject" : "更新钉钉待办",
        "description" : "应用可以调用该接口更新钉钉待办任务信息及状态",
        "executorIds": [unionId],          # 执行人
        "participantIds": [unionId],       # 参与人
    }
    
    return requests.put(url=url, headers=header, json=data)


def update_personStatus(unionId, taskId, accessToken):
    url = f"https://api.dingtalk.com/v1.0/todo/users/{unionId}/tasks/{taskId}/executorStatus"
    
    header = {
        "x-acs-dingtalk-access-token": accessToken,
        "Content-Type": "application/json"
    }
    
    data = {
        "executorStatusList" : [ {
        "id" : unionId,
        "isDone" : True
        } ]
    }
    
    return requests.put(url=url, headers=header, json=data)

def chek_task_list(unionId, accessToken):
    url = f"https://api.dingtalk.com/v1.0/todo/users/{unionId}/org/tasks/query"

    header = {
        "x-acs-dingtalk-access-token": accessToken,
        "Content-Type": "application/json"
    }

    data = {
        "nextToken": "0",
        "isDone": False          # 查未完成；True 查已完成
    }

    return requests.post(url=url, headers=header, json=data)

def creat_card_type(unionId, accessToken):
    url = f"https://api.dingtalk.com/v1.0/todo/users/{unionId}/configs/types"

    header = {
        "x-acs-dingtalk-access-token": accessToken,
        "Content-Type": "application/json"
    }

    data = {
        "cardType": 2,                      # 1 标准卡片 / 2 自定义卡片
        "icon": "https://img.alicdn.com/xxx.png",   # 换成真实可访问的 24x24 图片
        "description": "应用可以调用本接口新增一个待办卡片类型",
        "pcDetailUrlOpenMode": "PC_SLIDE",  # PC_SLIDE 侧边栏 / PC_BROWSER 浏览器
        "contentFieldList": [{
            "fieldKey": "teacher",
            "fieldType": "text",
            "nameI18n": {
                "zh_CN": "老师",
                "en_US": "Teacher"
            }
        }],
        "actionList": [{
            "actionKey": "approve",
            "buttonStyleType": 101,          # 101 蓝色主按钮 / 102 黑色副按钮
            "actionType": 2,                 # 目前只支持 2 直接跳转
            "url": "https://api.dingtalk.com/v1.0/todo/tasks?sourceId={0}&actionKey={1}&from={2}",
            "nameI18n": {
                "zh_CN": "同意",
                "en_US": "Approve"
            }
        }]
    }

    return requests.post(url=url, headers=header, json=data)

"""
------------------公告----------------------------------
"""
def get_blackboard_list(accessToken, operationUserid):
    url = "https://oapi.dingtalk.com/topapi/blackboard/listids"

    header = {
        "Content-Type": "application/x-www-form-urlencoded;charset=utf-8"
    }

    data = {
        "access_token": accessToken,
        "query_request": json.dumps({
            "operation_userid": operationUserid,
            "page_size": 10,
            "page": 1
        }, ensure_ascii=False)
    }

    return requests.post(url=url, headers=header, data=data)



def creat_blackboard(accessToken, operationUserid="400039432426094161"):
    url = "https://oapi.dingtalk.com/topapi/blackboard/create"

    header = {
        "Content-Type": "application/x-www-form-urlencoded;charset=utf-8"
    }

    data = {
        "access_token": accessToken,
        "create_request": json.dumps({
            "operation_userid": operationUserid,
            "blackboard_receiver": {"deptid_list": [-1]},
            "title": "入职须知",
            "content": "欢迎加入我们的大家庭"
        }, ensure_ascii=False)
    }

    return requests.post(url=url, headers=header, data=data)
    

def delete_blackboard(accessToken, blackboardId, operationUserid):
    url = "https://oapi.dingtalk.com/topapi/blackboard/delete"

    header = {
        "Content-Type": "application/x-www-form-urlencoded;charset=utf-8"
    }

    data = {
        "access_token": accessToken,
        "blackboard_id": blackboardId,
        "operation_userid": operationUserid
    }

    return requests.post(url=url, headers=header, data=data)


def update_blackboard(accessToken, blackboardId, operationUserid):
    url = "https://oapi.dingtalk.com/topapi/blackboard/update"

    header = {
        "Content-Type": "application/x-www-form-urlencoded;charset=utf-8"
    }

    data = {
        "access_token": accessToken,
        "update_request": json.dumps({
            "blackboard_id": blackboardId,
            "operation_userid": operationUserid,
            "title": "入职须知",
            "content": "欢迎加入我们的大家庭",
            "notify": False                      # 修改后不重复通知
        }, ensure_ascii=False)
    }

    return requests.post(url=url, headers=header, data=data)

def get_blackboard(accessToken, blackboardId, operationUserid):
    url = "https://api.dingtalk.com/v1.0/blackboard/get_blackboard"

    header = {
        "x-acs-dingtalk-access-token": accessToken
    }

    params = {
        "blackboardId": blackboardId,
        "operationUserId": operationUserid
    }

    return requests.get(url=url, headers=header, params=params)
"""
---------------------------------------------------------------------
"""
if __name__ =="__main__":
    
    accessToken = get_acctoken().get("accessToken")
    
    print(accessToken)
    
    adminUserId = "400039432426094161" 

    unid = get_unid("400039432426094161",accessToken).get("result").get("unionid")
    
    print(unid)
    
    # res = creat_task(unid, accessToken)
    # print(res.status_code)

    # data = res.json()
    # print(data)

    # taskId = data.get("id")          # ← 创建返回的 id 就是 taskId
    # print("taskId:", taskId)

    # res2 = delet_task(unid, taskId, accessToken)
    # print(res2.status_code)
    # print(res2.json())
    
    # res = update_task(unid, taskId, accessToken)
    # print(res.status_code)
    # print(res.json())
    
    # res = update_personStatus(unid, taskId, accessToken)
    # print(res.status_code)
    # print(res.json())
    
    # res = chek_task_list(unid, accessToken)
    # print(res.status_code)

    # data = res.json()
    # print(data)

    # for card in data.get("todoCards", []):
    #     print(card["taskId"], card["subject"], card["isDone"])
    
    # res = creat_card_type(unid, accessToken)
    # print(res.status_code)
    # print(res.json())
    
    # res = creat_blackboard(accessToken)
    # print(res.status_code)
    # print(res.json())
    
    # res = get_blackboard_list(accessToken, adminUserId)
    # print(res.status_code)
    # print(res.json())          

    # ids = res.json().get("result", [])
    # print(ids)

    # if ids:
    #     del_res = delete_blackboard(accessToken, ids[0], adminUserId)
    #     print(del_res.status_code)
    #     print(del_res.json())
    
    # list_res = get_blackboard_list(accessToken, adminUserId)
    # print("列表状态:", list_res.status_code)
    # print("列表返回:", list_res.json())

    # data = list_res.json()
    # if str(data.get("errcode")) != "0":
    #     raise SystemExit(f"获取公告ID列表失败: {data}")

    # ids = data.get("result") or []
    # if not ids:
    #     raise SystemExit("没有可查询的公告")

    # # 2. 取公告ID（这里取第一个）
    # blackboardId = ids[0]
    # print("blackboardId:", blackboardId)

    # # 3. 用 blackboardId 查详情（新版 v1.0 GET）
    # detail_res = get_blackboard(accessToken, blackboardId, adminUserId)
    # print("详情状态:", detail_res.status_code)