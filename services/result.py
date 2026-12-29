from models.result import db, Result
from models.video import Video
from models.record import Record
from models.report import Report
from utils.path_security import safe_path, stored_path

RESULT_FIELDS = {
    "ball_json_path": "ball_json_out_path",
    "pose_json_path": "pose_json_out_path",
    "ball_video_path": "ball_video_out_path",
    "pose_video_path": "pose_video_out_path",
    "segment_json_path": "segment_json_path",
    "annotated_video_path": "annotated_video_path",
    "recognition_json_path": "recognition_json_path",
}


class ResultService:
    @staticmethod
    def generate_result(record_id):
        stage = "读取记录"
        try:
            record = db.session.get(Record, record_id) if record_id else None
            if not record:
                return {"code": "-1", "message": "记录不存在"}
            video = db.session.get(Video, record.video_id) if record.video_id else None
            if not video:
                return {"code": "-1", "message": "视频不存在"}
            stage = "读取视频"
            path = str(safe_path(video.video_path, "video"))
            from aimodel.algorithm_logic import ball_detect, pose_detect, action_split, action_detect

            record.state = 1
            outputs = {"video_path": path}
            stages = [
                ("球体跟踪", ball_detect, {"video_path": "video_path"}),
                ("骨骼点检测", pose_detect, {"video_path": "ball_video_out_path"}),
                ("动作片段切分", action_split, {"ball_json_path": "ball_json_out_path"}),
                ("动作识别", action_detect, {
                    "video_input_path": "pose_video_out_path",
                    "pose_json_path": "pose_json_out_path",
                    "segment_json_path": "segment_json_path",
                }),
            ]
            for stage, operation, inputs in stages:
                success, values = operation(**{key: outputs[name] for key, name in inputs.items()})
                if not success:
                    db.session.rollback()
                    return {"code": "-1", "message": f"{stage}失败"}
                outputs.update(values)

            stage = "保存分析结果"
            fields = {field: stored_path(outputs[key]) for field, key in RESULT_FIELDS.items()}
            result = Result(video_id=record.video_id, **fields)
            record.state = 2
            db.session.add(result)
            db.session.flush()
            outputs["result_id"] = result.result_id
            db.session.commit()
            return {"code": 0, "message": "视频分析成功", "result": outputs}
        except (Exception, SystemExit):
            db.session.rollback()
            return {"code": "-1", "message": f"{stage}失败"}

    @staticmethod
    def get_result(result_id):
        result = db.session.get(Result, result_id) if result_id else None
        if not result:
            return {"code": "-1", "message": "分析结果不存在"}
        video = db.session.get(Video, result.video_id) if result.video_id else None
        if not video:
            return {"code": "-1", "message": "视频不存在"}
        report = Report.query.filter_by(result_id=result_id).first()
        data = result.to_dict()
        data.update(video_path=video.video_path, report_id=report.report_id if report else None)
        return {"code": 0, "message": "分析结果获取成功", "result": data}

    @staticmethod
    def set_result(result_id, update_data):
        try:
            result = db.session.get(Result, result_id) if result_id else None
            if not result:
                return {"code": "-1", "message": "分析结果不存在"}
            changes = {key: value for key, value in update_data.items() if key in RESULT_FIELDS}
            for field, value in changes.items():
                if value not in (None, ""):
                    kind = "json" if field.endswith("_json_path") else "video"
                    safe_path(value, kind, must_exist=False)
                    value = stored_path(value)
                setattr(result, field, value)
            db.session.commit()
            return {"code": "0", "message": "分析结果更新成功", "updated_fields": changes}
        except Exception:
            db.session.rollback()
            return {"code": "-1", "message": "分析结果更新失败"}
