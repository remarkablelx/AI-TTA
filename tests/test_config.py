import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from aimodel.report_gen import report
from app import create_app
from config import db_config


def test_environment_uri_compose_and_override(tmp_path, monkeypatch):
    monkeypatch.setattr(db_config, "ROOT", tmp_path)
    monkeypatch.delenv("DATABASE_URI", raising=False)
    monkeypatch.setenv("DB_USER", "sample")
    monkeypatch.setenv("DB_PASSWORD", "mock@:/?#")
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PORT", "3307")
    monkeypatch.setenv("DB_NAME", "example")
    uri = db_config.database_uri()
    assert uri.username == "sample" and uri.password == "mock@:/?#"
    assert uri.host == "localhost" and uri.port == 3307 and uri.database == "example"
    assert uri.password not in str(uri)
    monkeypatch.setenv("DATABASE_URI", "sqlite:///:memory:")
    assert db_config.database_uri() == "sqlite:///:memory:"
    app = create_app()
    assert not app.debug and app.test_client().get("/").data == b"ok"


def test_optional_dotenv(tmp_path, monkeypatch):
    monkeypatch.setattr(db_config, "ROOT", tmp_path)
    monkeypatch.delenv("DATABASE_URI", raising=False)
    (tmp_path / ".env").write_text("DATABASE_URI=sqlite:///:memory:\n")
    assert db_config.database_uri() == "sqlite:///:memory:"
    monkeypatch.setattr(db_config, "dotenv_values", None)
    monkeypatch.delenv("DATABASE_URI")
    assert db_config.database_uri().drivername == "mysql+pymysql"


def test_report_config_priority(tmp_path, monkeypatch):
    module = tmp_path / "aimodel/report_gen"
    module.mkdir(parents=True)
    monkeypatch.setattr(report, "MODULE_DIR", module)
    monkeypatch.chdir(module.parent)
    monkeypatch.delenv("QIANFAN_API_KEY", raising=False)
    (module.parent / ".env").write_text("QIANFAN_API_KEY=ignored\n")
    with pytest.raises(ValueError):
        report.load_environment()
    (tmp_path / ".env").write_text("QIANFAN_API_KEY=root_test\n")
    assert report.load_environment() == "root_test"
    (module / ".env").write_text("QIANFAN_API_KEY=module_test\n")
    assert report.load_environment() == "module_test"
    monkeypatch.setenv("QIANFAN_API_KEY", "env_test")
    assert report.load_environment() == "env_test"


def test_report_output_without_network(tmp_path, monkeypatch):
    module = tmp_path / "aimodel/report_gen"
    module.mkdir(parents=True)
    monkeypatch.setattr(report, "MODULE_DIR", module)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("QIANFAN_API_KEY", "mock")
    monkeypatch.setattr(report.time, "sleep", lambda _: None)
    sdk = Mock()
    monkeypatch.setitem(sys.modules, "openai", sdk)
    client = sdk.OpenAI.return_value
    client.chat.completions.create.return_value.choices = [Mock(message=Mock(content="sample"))]
    path = tmp_path / "input.json"
    path.write_text('{"instance_info":[{}]}')
    content, saved = report.generate_report(str(path))
    assert content == "sample"
    assert Path(saved).parent == module.parent / "report"
    assert Path(saved).read_text() == content
    client.close.assert_called_once()


def test_app_import_without_inference():
    assert not {"torch", "cv2", "mmaction", "mmpose", "openai"}.intersection(sys.modules)


@pytest.mark.parametrize("override", [False, True])
def test_run_config(monkeypatch, tmp_path, override):
    import runpy
    from flask import Flask

    monkeypatch.setattr(db_config, "ROOT", tmp_path)
    monkeypatch.setenv("DATABASE_URI", "sqlite:///:memory:")
    for key in ("FLASK_HOST", "FLASK_PORT", "FLASK_DEBUG"):
        monkeypatch.delenv(key, raising=False)
    if override:
        monkeypatch.setenv("FLASK_HOST", "127.0.0.1")
        monkeypatch.setenv("FLASK_PORT", "8081")
        monkeypatch.setenv("FLASK_DEBUG", "True")
    run = Mock()
    monkeypatch.setattr(Flask, "run", run)
    runpy.run_path("app.py", run_name="__main__")
    run.assert_called_once_with(host="127.0.0.1" if override else "0.0.0.0",
                                port=8081 if override else 5000, debug=override)
