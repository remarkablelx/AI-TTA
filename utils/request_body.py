from flask import request
from werkzeug.exceptions import BadRequest


def get_json_body():
    data = request.get_json(force=True, silent=True)
    if not isinstance(data, dict):
        raise BadRequest("请求体必须是有效的 JSON 对象")
    for key, value in data.items():
        if key.endswith("_id") and isinstance(value, (dict, list)):
            raise BadRequest("编号格式错误")
    return data
