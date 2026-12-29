import io
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from models.report import Report, db
from models.result import Result
from models.video import Video
from services.video import VideoService


READS = [
    ("/result/get_video", "video_path", "aimodel/video", "clip.mp4"),
    ("/result/get_video", "video_path", "aimodel/video_output", "out.mov"),
    ("/result/get_json", "json_path", "aimodel/json", "test.json"),
    ("/user/get_avatar", "avatar", "avatar", "photo.png"),
    ("/report/get_report", "report_id", "aimodel/report", "note.md"),
]


def read_file(client, endpoint, key, path):
    if key == "report_id":
        report = Report(pose_estimate=str(path))
        db.session.add(report)
        db.session.commit()
        path = report.report_id
    else:
        path = str(path)
    return client.post(endpoint, json={key: path})


@pytest.mark.parametrize("endpoint,key,directory,name", READS)
def test_downloads(client, tmp_path, endpoint, key, directory, name):
    folder = tmp_path / directory
    folder.mkdir(parents=True)
    target = folder / name
    target.write_bytes(b'{"ok":true}')
    for path in (target, target.relative_to(tmp_path).as_posix()):
        with read_file(client, endpoint, key, path) as response:
            assert response.status_code == 200
            if key == "json_path":
                assert response.json["json"] == {"ok": True}
            else:
                assert response.data == target.read_bytes()
    outside = tmp_path / name
    outside.write_bytes(target.read_bytes())
    bad = folder / "not-allowed.exe"
    bad.touch()
    for path in (outside, bad, f"{directory}/../{name}", f"{directory}/../{folder.name}/{name}",
                 f"..\\{name}", "C:\\outside\\" + name, f"{directory}/{name}\x00"):
        response = read_file(client, endpoint, key, path)
        assert response.status_code == 400
        assert response.json["code"] == "-1"
    target.unlink()
    assert read_file(client, endpoint, key, target).status_code == 404


def test_symlink_escape(client, tmp_path):
    folder = tmp_path / "avatar"
    folder.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "outside.jpg"
    target.write_bytes(b"outside")
    link = folder / "link.jpg"
    try:
        link.symlink_to(target)
    except OSError:
        # Windows without developer mode still allows a directory junction.
        import subprocess
        junction = folder / "subdir"
        subprocess.run(["cmd.exe", "/c", "mklink", "/J", str(junction), str(outside)], check=True)
        link = junction / target.name
    assert client.post("/user/get_avatar", json={"avatar": str(link)}).status_code == 400


UPLOADS = [
    ("/user/set_avatar", "avatar_file", "avatar", "头像.png"),
    ("/video/upload_video", "video_file", "aimodel/video", "比赛.mp4"),
]


@pytest.mark.parametrize("endpoint,key,directory,name", UPLOADS)
def test_uploads(client, user, tmp_path, monkeypatch, endpoint, key, directory, name):
    monkeypatch.setattr(VideoService, "get_info", lambda path: {"code": "0", "format": "MP4"})

    def upload(filename, **fields):
        return client.post(endpoint, data={
            "user_id": str(user.user_id), key: (io.BytesIO(b"sample"), filename), **fields,
        })

    for invalid in ("../" + name, "..\\" + name, str(tmp_path / name), "bad.exe",
                    "clip.mp4.exe", "C:\\outside\\" + name, "foo:bar.png"):
        assert upload(invalid).status_code == 400
    if key == "video_file":
        for invalid in ("../test.mp4", str(tmp_path / name), "bad.exe"):
            assert upload(name, video_name=invalid).status_code == 400
    assert not (tmp_path / directory).exists()

    paths = []
    for _ in range(2):
        response = upload(name)
        assert response.json["code"] == "0"
        path = Path(response.json.get("avatar") or response.json["video_info"]["video_path"])
        path = tmp_path / path
        assert path.parent == tmp_path / directory
        assert path.suffix == Path(name).suffix
        assert path.read_bytes() == b"sample"
        paths.append(path)
    assert paths[0] != paths[1]


def test_failed_upload_and_capture_release(client, tmp_path, monkeypatch):
    cv2 = Mock()
    capture = cv2.VideoCapture.return_value
    capture.isOpened.return_value = False
    monkeypatch.setitem(sys.modules, "cv2", cv2)
    response = client.post("/video/upload_video", data={"video_file": (io.BytesIO(b"bad"), "test.mp4")})
    assert response.json["code"] == "-1"
    capture.release.assert_called_once()
    assert not list((tmp_path / "aimodel/video").iterdir())
    assert Video.query.count() == 0
    response = client.post("/user/set_avatar", data={"user_id": "42", "avatar_file": (io.BytesIO(), "a.png")})
    assert response.json["code"] == "-1"
    assert not (tmp_path / "avatar").exists()


def test_stored_path_injection(client, tmp_path):
    outside = tmp_path / "outside.json"
    outside.write_text("{}")
    result = Result(pose_json_path=str(outside))
    db.session.add(result)
    db.session.commit()
    assert client.post("/report/create_report", json={"result_id": result.result_id}).json["code"] == "-1"
    assert Report.query.count() == 0
    assert client.post("/video/set_path", json={"new_path": "../bad.mp4"}).status_code == 400
    assert client.post("/report/set_report", json={"update_data": "../bad.md"}).status_code == 400


def test_long_paths_remain_readable(client, tmp_path):
    from utils.path_security import stored_path

    folder = tmp_path / "aimodel/json"
    folder.mkdir(parents=True)
    path = folder / ("example" * 10 + ".json")
    path.write_text("[]")
    value = stored_path(path)
    assert len(value) <= 100
    assert client.post("/result/get_json", json={"json_path": value}).json["json"] == []
