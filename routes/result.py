import json
from flask import Blueprint, jsonify, send_file
from services.result import ResultService
from utils.path_security import VIDEO_TYPES, safe_path
from utils.request_body import get_json_body

result = Blueprint('result', __name__)


@result.route('/generate_result',methods=["POST"])
def generate_result():
    """生成分析结果"""
    # 获取请求JSON数据：分析记录编号
    data = get_json_body()
    record_id = data.get('record_id')
    res = ResultService.generate_result(record_id)
    return jsonify(res)

@result.route('/get_result',methods=["POST"])
def get_result():
    """获取分析结果"""
    # 获取请求JSON数据：分析结果编号
    data = get_json_body()
    result_id = data.get('result_id')
    res = ResultService.get_result(result_id)
    return jsonify(res)

@result.route('/set_result',methods=["POST"])
def set_result():
    """更新分析结果"""
    #定义可修改的字段
    data = get_json_body()
    return jsonify(ResultService.set_result(data.get("result_id"), data))


@result.route('/get_video',methods=["POST"])
def get_video():
    """根据视频路径上传视频"""
    data = get_json_body()
    path = safe_path(data.get("video_path"), "video")
    return send_file(path, mimetype=VIDEO_TYPES[path.suffix.lower()], conditional=True, etag=True)


@result.route('/get_json', methods=["POST"])
def get_json():
    path = safe_path(get_json_body().get("json_path"), "json")
    try:
        with path.open(encoding="utf-8") as file:
            return {"code": "0", "message": "文件获取成功", "json": json.load(file)}
    except (ValueError, OSError):
        return {"code": "-1", "message": "JSON 文件读取失败"}, 400
