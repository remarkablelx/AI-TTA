from flask import Blueprint, request, jsonify, send_file
from services.user import UserService
from utils.path_security import safe_path, upload_path
from utils.request_body import get_json_body

user = Blueprint('user', __name__)


@user.route('/captcha', methods=["POST"])
def captcha():
    """生成验证码"""
    result = UserService.create_captcha()
    return jsonify(result)

@user.route('/register', methods=["POST"])
def register():
    """用户注册"""
    # 获取请求JSON数据：用户账号，用户密码，验证码编号，验证码内容
    data = get_json_body()
    account = data.get('account')
    password = data.get('password')
    captcha_id = data.get('captcha_id')
    captcha_text = data.get('captcha_text')
    result = UserService.register(account, password, captcha_id, captcha_text)
    return jsonify(result)

@user.route('/password_login', methods=["POST"])
def password_login():
    """用户使用密码登录"""
    # 获取请求JSON数据：用户账号，用户密码
    data = get_json_body()
    account = data.get('account')
    password = data.get('password')
    result = UserService.password_login(account, password)
    return jsonify(result)

@user.route('/captcha_login', methods=["POST"])
def captcha_login():
    """用户使用密码登录"""
    # 获取请求JSON数据：用户账号，验证码编号，验证码内容
    data = get_json_body()
    account = data.get('account')
    captcha_id = data.get('captcha_id')
    captcha_text = data.get('captcha_text')
    result = UserService.captcha_login(account, captcha_id, captcha_text)
    return jsonify(result)


@user.route('/cancel_account', methods=["POST"])
def cancel_account():
    """注销账号"""
    # 获取请求JSON数据：用户编号，验证码编号，验证码内容
    data = get_json_body()
    user_id = data.get('user_id')
    captcha_id = data.get('captcha_id')
    captcha_text = data.get('captcha_text')
    result = UserService.cancel_account(user_id, captcha_id, captcha_text)
    return jsonify(result)

@user.route('/set_password', methods=["POST"])
def set_password():
    """重新设置密码"""
    # 获取请求JSON数据：用户账号，新密码，验证码编号，验证码内容
    data = get_json_body()
    user_id = data.get('user_id')
    new_password = data.get('new_password')
    captcha_id = data.get('captcha_id')
    captcha_text = data.get('captcha_text')
    result = UserService.set_password(user_id, new_password, captcha_id, captcha_text)
    return jsonify(result)

@user.route('/set_personal_info', methods=["POST"])
def set_personal_info():
    """更新个人信息"""
    # 定义可修改的字段
    data = get_json_body()
    return jsonify(UserService.update_personal_info(data.get("user_id"), data))


@user.route('/get_personal_info', methods=["POST"])
def get_personal_info():
    """获取个人详细信息"""
    # 获取请求JSON数据：用户编号
    data = get_json_body()
    user_id = data.get('user_id')
    result = UserService.get_user_info(user_id)
    return jsonify(result)

@user.route('/set_avatar', methods=["POST"])
def set_avatar():
    """设置用户头像"""
    if 'avatar_file' not in request.files:
        return {'code': '-1', 'message': '未上传文件'}
    file = request.files['avatar_file']

    user_id = request.form.get('user_id')

    path = upload_path(file.filename, "avatar")
    return jsonify(UserService.set_avatar(file, user_id, str(path)))


@user.route('/get_avatar', methods=["POST"])
def get_avatar():
    path = safe_path(get_json_body().get("avatar"), "avatar")
    return send_file(path, conditional=True, etag=True)
