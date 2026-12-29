from contextlib import contextmanager
from pathlib import Path, PureWindowsPath
from uuid import uuid4

from flask import current_app
from werkzeug.exceptions import BadRequest, NotFound
from werkzeug.utils import secure_filename

VIDEO_TYPES = {
    ".mp4": "video/mp4", ".mov": "video/quicktime", ".avi": "video/x-msvideo",
    ".mkv": "video/x-matroska", ".webm": "video/webm",
}
RULES = {
    "video": (("aimodel/video", "aimodel/video_output"), VIDEO_TYPES),
    "json": (("aimodel/json",), {".json"}),
    "avatar": (("avatar",), {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}),
    "report": (("aimodel/report",), {".md", ".txt", ".pdf"}),
}


def _parts(value):
    if not isinstance(value, str) or not value or "\x00" in value:
        raise BadRequest("路径格式错误")
    windows = PureWindowsPath(value)
    if value.replace("\\", "/").startswith("//") or (windows.drive and not windows.is_absolute()):
        raise BadRequest("不允许使用网络路径或盘符相对路径")
    path = Path(value.replace("\\", "/"))
    if windows.drive and not path.drive:
        raise BadRequest("路径盘符无效")
    for part in path.parts:
        if part != path.anchor and (":" in part or part.endswith((" ", "."))):
            raise BadRequest("禁止使用不安全的路径")
    return path


def safe_path(value, kind, *, must_exist=True):
    path = _parts(value)
    root = Path(current_app.config["PROJECT_ROOT"]).resolve()
    directories, extensions = RULES[kind]
    if path.suffix.lower() not in extensions:
        raise BadRequest("不支持的文件类型")
    candidate = root / path
    for directory in directories:
        allowed = root / directory
        if not candidate.is_relative_to(allowed):
            continue
        try:
            resolved = candidate.resolve()
            if allowed.resolve() != allowed or not resolved.is_relative_to(allowed):
                break
            if resolved.suffix.lower() not in extensions:
                break
            if must_exist and not resolved.is_file():
                raise NotFound("文件不存在")
            return resolved
        except (OSError, RuntimeError):
            break
    raise BadRequest("文件不在允许的目录内")


def upload_path(filename, kind, display_name=None):
    path = _parts(filename)
    if filename.startswith("..") or path.name != filename or "/" in filename or "\\" in filename:
        raise BadRequest("上传文件名不能包含路径")
    if display_name is not None:
        name = _parts(display_name)
        if display_name.startswith("..") or name.name != display_name or "/" in display_name or "\\" in display_name:
            raise BadRequest("文件名不能包含路径")
        if name.suffix and name.suffix.lower() not in RULES[kind][1]:
            raise BadRequest("不支持的文件类型")
    stem = secure_filename(path.stem)[:20] or kind
    filename = f"{stem}_{uuid4().hex[:16]}{path.suffix.lower()}"
    directory = RULES[kind][0][0]
    return safe_path(f"{directory}/{filename}", kind, must_exist=False)


def stored_path(value):
    """已有 MySQL 路径列仅容纳 100 个字符，长路径改存项目相对路径。"""
    path = Path(value)
    if path.is_absolute() and len(str(path)) > 100:
        root = Path(current_app.config["PROJECT_ROOT"]).resolve()
        return path.relative_to(root).as_posix()
    return str(value)


@contextmanager
def save_upload(stream, value, kind):
    path = safe_path(value, kind, must_exist=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    output = path.open("xb")
    try:
        with output:
            stream.save(output)
        yield path
    except Exception:
        path.unlink(missing_ok=True)
        raise
