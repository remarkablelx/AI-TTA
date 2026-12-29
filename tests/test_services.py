import json

import pytest

from aimodel import algorithm_logic
from models.record import Record, db
from models.report import Report
from models.result import Result
from models.user import User
from models.video import Video
from services.result import ResultService
from services.user import UserService


@pytest.mark.parametrize("body", [b"", b"{", b"null", b"[]", b"1"])
def test_invalid_json_on_all_json_routes(client, body):
    for rule in client.application.url_map.iter_rules():
        if "POST" not in rule.methods or rule.rule in {"/user/captcha", "/user/set_avatar", "/video/upload_video"}:
            continue
        response = client.post(rule.rule, data=body)
        assert response.status_code == 400, rule.rule
        assert response.json["code"] == "-1"


def test_user_lifecycle(client):
    credentials = {"account": "12345678901", "password": "test-only"}
    captcha = client.post("/user/captcha").json
    response = client.post("/user/register", data=json.dumps({**credentials, **captcha}))
    assert response.json["code"] == "0"
    uid = response.json["user_id"]
    assert client.post("/user/password_login", json=credentials).json["user_id"] == uid
    assert client.post("/user/password_login", json={**credentials, "password": "wrong"}).json["code"] == "-1"
    updates = {"nickname": "Test", "password": "invalid", "user_id": 99, "user_password": "bad", "is_admin": 1}
    assert UserService.update_personal_info(uid, updates)["updated_fields"] == {"nickname": "Test"}
    assert client.post("/user/password_login", json=credentials).json["user_id"] == uid
    info = client.post("/user/get_personal_info", json={"user_id": uid}).json
    assert info["message"] == "获取个人信息成功"
    assert info["user_info"]["nickname"] == "Test"
    assert "password" not in info["user_info"]
    assert "password" not in client.post("/admin/get_user_info", json={"user_id": uid}).json["user_info"]
    assert client.post("/user/cancel_account", json={"user_id": uid, **client.post("/user/captcha").json}).json["code"] == "0"
    assert User.query.count() == 0


@pytest.mark.parametrize("url,key", [
    ("/user/get_personal_info", "user_id"), ("/admin/get_user_info", "user_id"),
    ("/admin/delete_record", "record_id"), ("/record/get_record", "record_id"),
    ("/record/set_record", "record_id"), ("/record/delete_record", "record_id"),
    ("/result/get_result", "result_id"), ("/result/set_result", "result_id"),
    ("/result/generate_result", "record_id"), ("/report/create_report", "result_id"),
    ("/video/get_video_info", "video_id"),
])
def test_missing_rows(client, url, key):
    assert client.post(url, json={key: 999}).json["code"] == "-1"


def test_cleanup_shared_video(client, user):
    video = Video()
    other = User(account="222", password="unused")
    db.session.add_all([video, other])
    db.session.flush()
    result = Result(video_id=video.video_id)
    db.session.add_all([result, Record(user_id=user.user_id, video_id=video.video_id),
                        Record(user_id=other.user_id, video_id=video.video_id)])
    db.session.flush()
    db.session.add(Report(result_id=result.result_id))
    db.session.commit()
    uid = other.user_id
    client.post("/user/cancel_account", json={"user_id": user.user_id, **client.post("/user/captcha").json})
    assert Video.query.count() == Result.query.count() == Report.query.count() == 1
    assert client.post("/admin/delete_user", json={"user_id": uid}).json["code"] == 0
    assert Record.query.count() == Video.query.count() == Result.query.count() == Report.query.count() == 0


def test_result_fields(client):
    row = Result(video_id=123)
    db.session.add(row)
    db.session.commit()
    assert ResultService.get_result(row.result_id)["code"] == "-1"
    data = {"pose_json_path": "aimodel/json/test.json", "video_id": 8, "result_id": 54}
    assert ResultService.set_result(row.result_id, data)["updated_fields"] == {"pose_json_path": data["pose_json_path"]}
    assert row.video_id == 123
    assert ResultService.set_result(row.result_id, {"pose_json_path": "../private.json"})["code"] == "-1"
    assert row.pose_json_path == data["pose_json_path"]


@pytest.mark.parametrize("failure", ["missing_video", "missing_file", "ball_detect", "pose_detect",
                                     "action_split", "action_detect", "exception", "exit", None])
def test_pipeline(client, tmp_path, monkeypatch, failure):
    path = tmp_path / "aimodel/video/test.mp4"
    path.parent.mkdir(parents=True)
    if failure != "missing_file":
        path.touch()
    video = Video(video_path=str(path))
    db.session.add(video)
    db.session.flush()
    record = Record(video_id=video.video_id if failure != "missing_video" else 999, state=0)
    db.session.add(record)
    db.session.commit()

    def stage(name, outputs):
        def run(**kwargs):
            if failure == "exception":
                raise RuntimeError("private detail")
            if failure == "exit":
                raise SystemExit(1)
            return (False, {}) if failure == name else (True, outputs)
        return run

    for name, fields in {
        "ball_detect": ["ball_video_out_path", "ball_json_out_path"],
        "pose_detect": ["pose_video_out_path", "pose_json_out_path"],
        "action_split": ["segment_json_path"],
        "action_detect": ["annotated_video_path", "recognition_json_path"],
    }.items():
        monkeypatch.setattr(algorithm_logic, name, stage(name, dict.fromkeys(fields, "mock")))
    response = client.post("/result/generate_result", json={"record_id": record.record_id})
    if failure:
        assert response.json["code"] == "-1"
        assert "private detail" not in response.json["message"]
        assert record.state == 0 and Result.query.count() == 0
    else:
        assert response.json["code"] == 0
        assert record.state == 2 and Result.query.count() == 1
    assert client.get("/").data == b"ok"


def test_record_fields_and_cancel_without_results(client, user):
    video = Video(video_name="original")
    db.session.add(video)
    db.session.flush()
    row = Record(user_id=user.user_id, video_id=video.video_id)
    db.session.add(row)
    db.session.commit()
    payload = {"record_id": row.record_id, "user_id": 123, "video_id": 777, "state": 1,
               "video_name": "updated", "expiration_time": "2026-12-01T00:00:00"}
    assert client.post("/record/set_record", json=payload).json["code"] == "0"
    assert row.user_id == user.user_id and row.video_id == video.video_id
    info = client.post("/record/get_record", json={"record_id": row.record_id}).json["record"]
    assert info["video_name"] == "updated" and info["result_id"] is None
    response = client.post("/user/cancel_account", json={"user_id": user.user_id, **client.post("/user/captcha").json})
    assert response.json["code"] == "0"
    assert Video.query.count() == Record.query.count() == 0
