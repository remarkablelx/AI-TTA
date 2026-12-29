from models.record import Record, db
from models.report import Report
from models.result import Result
from models.video import Video


def remove_unused_videos(video_ids):
    if not video_ids:
        return
    shared = db.session.query(Record.video_id).filter(Record.video_id.in_(video_ids))
    unused = video_ids - {video_id for video_id, in shared}
    if not unused:
        return
    results = Result.query.filter(Result.video_id.in_(unused))
    result_ids = [result.result_id for result in results]
    if result_ids:
        Report.query.filter(Report.result_id.in_(result_ids)).delete()
        results.delete()
    Video.query.filter(Video.video_id.in_(unused)).delete()


def remove_user(user):
    records = Record.query.filter_by(user_id=user.user_id)
    video_ids = {record.video_id for record in records if record.video_id is not None}
    records.delete()
    remove_unused_videos(video_ids)
    db.session.delete(user)
