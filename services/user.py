from models.user import db, User
from services.cleanup import remove_user
from utils.path_security import save_upload, stored_path
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import secrets
import string

# 验证码存储
captcha_storage = {}
CAPTCHA_EXPIRATION = 300  # 验证码有效期5分钟


class UserService:
    @staticmethod
    def generate_captcha(length=4):
        """生成验证码文本
        :param length: 验证码长度
        :return: 验证码文本
        """
        # 生成随机字符:数字+大写字母
        characters = string.digits + string.ascii_uppercase
        captcha_text = ''.join(secrets.choice(characters) for _ in range(length))

        return captcha_text

    @staticmethod
    def create_captcha():
        """创建验证码并存储
        :return: 包含验证码ID和文本的字典
        """
        captcha_id = secrets.token_urlsafe(24)
        captcha_text = UserService.generate_captcha()
        # 存储验证码
        captcha_storage[captcha_id] = {
            'text': captcha_text,
            'expire_at': datetime.now() + timedelta(seconds=CAPTCHA_EXPIRATION)
        }
        return  {
            'code':'0',
            'captcha_id': captcha_id,
            'captcha_text': captcha_text
        }

    @staticmethod
    def verify_captcha(captcha_id, user_input):
        """验证用户输入的验证码
        :param captcha_id: 验证码ID
        :param user_input: 用户输入的验证码
        :return: 验证是否通过
        """
        if not isinstance(captcha_id, str) or not isinstance(user_input, str):
            return False
        captcha_data = captcha_storage.pop(captcha_id, None)
        if not captcha_data:
            return False
        # 检查是否过期
        if datetime.now() > captcha_data['expire_at']:
            # 清理过期验证码
            return False
        return user_input.upper() == captcha_data["text"].upper()

    @staticmethod
    def register(account, password, captcha_id, captcha_input):
        """
        用户注册（需要图形验证码）
        :param account: 手机号/账号
        :param password: 密码
        :param captcha_id: 验证码ID
        :param captcha_input: 用户输入的验证码
        :return: 操作结果
        """
        # 验证图形验证码
        if not UserService.verify_captcha(captcha_id, captcha_input):
            return {
                'code': '-1',
                'message': '图形验证码错误或已过期'
            }

        # 检查账号是否已存在
        if not isinstance(account, str) or not account or not isinstance(password, str) or not password:
            return {"code": "-1", "message": "账号和密码不能为空"}
        if User.query.filter_by(account=account).first():
            return {
                'code': '-1',
                'message': '账号已存在'
            }

        try:
            # 创建新用户
            new_user = User(
                account=account,
                password=generate_password_hash(password),
                register_time=datetime.now(),
            )

            db.session.add(new_user)
            db.session.commit()

            return {
                'code': '0',
                'message': '注册成功',
                'user_id': new_user.user_id,
                'register_time': new_user.register_time
            }
        except Exception:
            db.session.rollback()
            return {
                'code': '-1',
                'message': '注册失败'
            }

    @staticmethod
    def password_login(account, password):
        """密码登录
        :param account: 账号
        :param password: 密码
        :return: 登录结果字典
        """
        if not isinstance(account, str):
            return {"code": "-1", "message": "账号格式错误"}
        user = User.query.filter_by(account=account).first()

        if not user:
            return {
                'code': '-1',
                'message': '账号不存在'
            }

        if not isinstance(password, str) or not check_password_hash(user.password, password):
            return {
                'code': '-1',
                'message': '密码错误'
            }

        return {
            'code': '0',
            'message': '登录成功',
            'user_id': user.user_id,
            'nickname': user.nickname,
            'avatar': user.avatar
        }

    @staticmethod
    def captcha_login(account, captcha_id, captcha_text):
        """验证码登录
        :param account: 账号
        :param captcha_id: 验证码ID
        :param captcha_text: 验证码文本
        :return: 登录结果字典
        """
        # 验证验证码
        if not isinstance(account, str) or not UserService.verify_captcha(captcha_id, captcha_text):
            return {
                'code': '-1',
                'message': '短信验证码错误或已过期'
            }

        if not isinstance(account, str):
            return {"code": "-1", "message": "账号格式错误"}
        user = User.query.filter_by(account=account).first()
        if not user:
            return {
                'code': '-1',
                'message': '账号不存在'
            }

        return {
            'code': '0',
            'message': '登录成功',
            'user_id': user.user_id,
            'nickname': user.nickname,
            'avatar': user.avatar
        }

    @staticmethod
    def cancel_account(user_id, captcha_id, captcha_input):
        """
        注销账号
        :param user_id: 用户编号
        :param captcha_id: 验证码ID
        :param captcha_input: 用户输入的验证码
        :return: 操作结果
        """
        # 验证图形验证码
        if not UserService.verify_captcha(captcha_id, captcha_input):
            return {
                'code': '-1',
                'message': '验证码错误或已过期'
            }

        user = db.session.get(User, user_id)
        if not user:
            return {
                'code': '-1',
                'message': '用户不存在'
            }

        try:
            remove_user(user)
            db.session.commit()

            return {
                'code': '0',
                'message': '账号注销成功'
            }
        except Exception:
            db.session.rollback()
            return {
                'code': '-1',
                'message': '账号注销失败'
            }

    @staticmethod
    def set_password(user_id, new_password, captcha_id, captcha_input):
        """
        修改密码
        :param user_id: 用户编号
        :param new_password: 新密码
        :param captcha_id: 图形验证码ID
        :param captcha_input: 用户输入的图形验证码
        :return: 操作结果
        """
        # 验证验证码
        if not UserService.verify_captcha(captcha_id, captcha_input):
            return {
                'code': '-1',
                'message': '图形验证码错误或已过期'
            }

        user = db.session.get(User, user_id)

        if not user:
            return {'code': '-1', 'message': '用户不存在'}

        try:
            if not isinstance(new_password, str) or not new_password:
                return {"code": "-1", "message": "新密码不能为空"}
            user.password = generate_password_hash(new_password)
            db.session.commit()

            return {'code': '0', 'message': '密码修改成功'}
        except Exception:
            db.session.rollback()
            return {'code': '-1', 'message': '密码修改失败'}

    @staticmethod
    def set_avatar(file_stream, user_id, avatar_path):
        user = db.session.get(User, user_id) if user_id else None
        if not user:
            return {"code": "-1", "message": "用户不存在"}
        try:
            with save_upload(file_stream, avatar_path, "avatar") as path:
                user.avatar = stored_path(path)
                db.session.commit()
            return {"code": "0", "message": "头像设置成功", "avatar": user.avatar}
        except Exception:
            db.session.rollback()
            return {"code": "-1", "message": "头像设置失败"}

    @staticmethod
    def update_personal_info(user_id, update_data):
        """更新用户个人信息
        :param user_id: 用户编号
        :param update_data: 更新数据字典
        :return: 操作结果字典
        """
        try:
            user = db.session.get(User, user_id)
            if not user:
                return {
                    'code': '-1',
                    'message': '用户不存在'
                }

            # 遍历更新字段
            allowed = {"nickname", "sex", "email", "note", "height", "weight", "location", "birth"}
            update_data = {key: value for key, value in update_data.items() if key in allowed}
            if isinstance(update_data.get("birth"), str):
                update_data["birth"] = datetime.fromisoformat(update_data["birth"]) if update_data["birth"] else None
            for field, value in update_data.items():
                setattr(user, field, value)

            # 保存到数据库
            db.session.commit()

            return {
                'code': '1',
                'message': '个人信息更新成功',
                'updated_fields': { f"{field}": value for field, value in update_data.items() }
            }

        except Exception:
            db.session.rollback()
            return {
                'code': '-1',
                'message': '更新个人信息失败'
            }

    @staticmethod
    def get_user_info(user_id):
        try:
            user = db.session.get(User, user_id)

            if not user:
                return {'code': '-1', 'message': '用户不存在'}
            return {
                'code': '1',
                'message': '获取个人信息成功',
                'user_info':user.to_dict()
            }
        except Exception:
            return {
                'code': '-1',
                'message': '获取个人信息失败'
            }