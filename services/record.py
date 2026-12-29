from models.record import db, Record
from models.video import Video
from models.result import Result
from datetime import datetime, timedelta
from models.user import User
from sqlalchemy import or_

class RecordService:
    @staticmethod
    def all_record(user_id, page_num = 1, page_size = 10):
        """获取指定用户的所有分析记录（分页）
        :param user_id: 用户ID
        :param page_num: 当前页码
        :param page_size: 每页数量
        :return: 包含记录列表的字典
        """
        try:
            # 查询记录并关联视频表获取视频名称
            query = (
                db.session.query(
                    Record,
                    Video.video_name
                )
                .outerjoin(Video, Record.video_id == Video.video_id)
                .filter(Record.user_id == user_id)
            )

            pagination = query.paginate(page=page_num, per_page=page_size, error_out=False)
            records = pagination.items

            result = []
            for record, video_name in records:
                record_data = record.to_dict()
                record_data['video_name'] = video_name
                result.append(record_data)

            return {
                'code': '0',
                'message': '记录获取成功',
                'records': result,
                'pagination': {
                    'total': pagination.total,
                    'pages': pagination.pages,
                    'current_page': page_num,
                    'per_page': page_size
                }
            }
        except Exception:
            return {
                'code': '-1',
                'message': '获取分析记录失败'
            }

    @staticmethod
    def add_record(video_id, user_id):
        """创建新的分析记录
        :param video_id: 视频ID
        :param user_id: 用户ID
        :return: 操作结果字典
        """
        try:
            # 创建新记录对象
            if not video_id or not db.session.get(Video, video_id):
                return {"code": "-1", "message": "视频不存在"}
            if not user_id or not db.session.get(User, user_id):
                return {"code": "-1", "message": "用户不存在"}
            new_record = Record(
                video_id = video_id,
                user_id = user_id,
                state = 0, #初始为0，未处理
                time = datetime.now(),
                expiration_time = datetime.now()+timedelta(days=30) # 默认30天后过期
            )
            db.session.add(new_record)
            db.session.commit()
            return  {
                'code':'0',
                'message':'记录添加成功',
                'record':new_record.to_dict()
            }
        except Exception:
            db.session.rollback()
            return {
                'code': '-1',
                'message': '记录添加失败'
            }

    @staticmethod
    def get_record(record_id):
        """根据记录ID获取分析记录详情
        :param record_id: 记录ID
        :return: 包含记录详情的字典
        """
        try:
            record = db.session.get(Record, record_id)
            if not record:
                return {"code": "-1", "message": "记录不存在"}
            video = db.session.get(Video, record.video_id) if record.video_id else None
            video_name = video.video_name if video else None
            result = Result.query.filter_by(video_id=record.video_id).order_by(Result.result_id.desc()).first() if video else None
            result_id = result.result_id if result else None

            record_data = record.to_dict()
            record_data['video_name'] = video_name
            record_data['result_id'] = result_id
            return {
                'code': '0',
                'message': '记录获取成功',
                'record':record_data
            }
        except Exception:
            return {
                'code': '-1',
                'message': '记录获取失败'
            }

    @staticmethod
    def set_record(record_id, data):
        """更新记录信息
        :param record_id: 记录ID
        :param data: 更新数据字典
        :return: 操作结果字典
        """
        try:
            # 获取记录
            record = db.session.get(Record, record_id)
            if not record:
                return {"code": "-1", "message": "记录不存在"}
            # 更新记录字段
            if "video_name" in data:
                video = db.session.get(Video, record.video_id) if record.video_id else None
                if not video:
                    return {"code": "-1", "message": "视频不存在"}
                video.video_name = data["video_name"]
            if "state" in data:
                record.state = data["state"]
            if "expiration_time" in data:
                value = data["expiration_time"]
                record.expiration_time = datetime.fromisoformat(value) if isinstance(value, str) and value else value or None

            db.session.commit()
            return {
                'code': '0',
                'message': '记录更新成功',
                'record': record.to_dict()
            }
        except Exception:
            db.session.rollback()
            return {
                'code': '-1',
                'message': '记录更新失败'
            }

    @staticmethod
    def delete_record(record_id):
        """删除分析记录
        :param record_id: 记录ID
        :return: 操作结果字典
        """
        try:
            # 获取记录
            record = db.session.get(Record, record_id)
            if not record:
                return {"code": "-1", "message": "记录不存在"}

            db.session.delete(record)
            db.session.commit()
            return {
                'code': '0',
                'message': '记录删除成功',
                'record_id': record_id
            }
        except Exception:
            db.session.rollback()
            return {
                'code': '-1',
                'message': '记录删除失败'
            }

    @staticmethod
    def search_record(user_id, search='', state=None, sort='time_desc', page_num=1, page_size=10):
        """多条件筛选分析记录
        :param user_id: 用户ID
        :param search: 搜索关键字
        :param state: 记录状态筛选
        :param sort: 排序方式
        :param page_num: 当前页码
        :param page_size: 每页数量
        :return: 包含筛选结果的字典
        """
        try:
            query = db.session.query(
                Record,
                Video.video_name
            ).outerjoin(
                Video, Record.video_id == Video.video_id
            ).filter(
                Record.user_id == user_id
            )


            # 状态筛选
            if state is not None:
                query = query.filter(Record.state == state)

            # 关键字搜索
            if search:
                query = query.filter(
                    or_(
                        Record.time.ilike(f'%{search}%'),
                        Video.video_name.ilike(f'%{search}%')
                    )
                )

            # 排序处理
            sort_mapping = {
                'time_asc': Record.time.asc(),
                'time_desc': Record.time.desc()
            }
            query = query.order_by(sort_mapping.get(sort, Record.time.desc()))

            # 分页
            pagination = query.paginate(page=page_num, per_page=page_size, error_out=False)
            records = pagination.items

            result = []
            for record, video_name in records:
                record_data = record.to_dict()
                record_data['video_name'] = video_name
                result.append(record_data)

            return {
                'code': '0',
                'message': '记录筛选成功',
                'records': result,
                'pagination': {
                    'total': pagination.total,
                    'pages': pagination.pages,
                    'current_page': page_num,
                    'per_page': page_size
                }
            }
        except Exception:
            db.session.rollback()
            return {
                'code': '-1',
                'message': '记录筛选失败'
            }