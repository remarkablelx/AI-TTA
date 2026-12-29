from flask import Blueprint, request, jsonify
from services.video import VideoService
from utils.path_security import safe_path, upload_path
from utils.request_body import get_json_body

video = Blueprint('video', __name__)


@video.route('/upload_video', methods=["POST"])
def upload_video():
    """上传视频"""
    # 检查请求中是否包含文件
    if 'video_file' not in request.files:
        return {'code': '-1', 'message': '未上传文件'}
    file = request.files['video_file']
    name = request.form.get("video_name") or file.filename
    path = upload_path(file.filename, "video", name)
    return jsonify(VideoService.upload_video(file, str(path), name))


@video.route('/get_video_info', methods=["POST"])
def get_video_info():
    """获取视频信息"""
    # 获取请求JSON数据：视频编号
    data=get_json_body()
    video_id = data.get("video_id")
    result = VideoService.get_video_info(video_id)
    return jsonify(result)

@video.route('/set_name', methods=["POST"])
def set_name():
    """设置视频名称"""
    # 获取请求JSON数据：视频编号，新名称
    data=get_json_body()
    video_id = data.get("video_id")
    new_name = data.get("new_name")
    result = VideoService.set_name(video_id, new_name)
    return jsonify(result)

@video.route('/set_path', methods=["POST"])
def set_path():
    """设置视频路径"""
    # 获取请求JSON数据：视频编号，新路径
    data=get_json_body()
    video_id = data.get("video_id")
    new_path = str(safe_path(data.get("new_path"), "video"))
    result = VideoService.set_path(video_id, new_path)
    return jsonify(result)
