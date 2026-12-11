"""Linux 支持回归：CLI 探测与 XML 后缀兼容。

这两个行为都是在 Linux + Charles 5.2.3 上实测时发现缺失的：
- `_detect_charles_cli_path()` 只探测 Windows / macOS，Linux 上恒为 None，
  native 会话转换 fallback 不可用。
- `probe_session_source()` 只认 `.xml`，而 Charles 5 官方转换/导出产物是
  `.chlsx`，导致 `reverse_import_session` 直接拒绝。
"""

from __future__ import annotations

import sys

import pytest

from charles_mcp.config import Config, _detect_charles_cli_path
from charles_mcp.reverse.ingest.sources import SessionSource, probe_session_source
from charles_mcp.reverse.models import CaptureSourceFormat


def test_detect_cli_path_prefers_explicit_env(monkeypatch, tmp_path) -> None:
    fake = tmp_path / "charles"
    fake.write_text("#!/bin/sh\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("CHARLES_CLI_PATH", str(fake))
    assert _detect_charles_cli_path() == str(fake)


def test_detect_cli_path_on_linux_finds_path_entry(monkeypatch, tmp_path) -> None:
    if sys.platform == "win32" or sys.platform == "darwin":
        pytest.skip("Linux-specific detection")

    fake = tmp_path / "charles"
    fake.write_text("#!/bin/sh\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.delenv("CHARLES_CLI_PATH", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert _detect_charles_cli_path() == str(fake)


def test_config_exposes_detected_cli_path_on_linux(monkeypatch, tmp_path) -> None:
    if sys.platform == "win32" or sys.platform == "darwin":
        pytest.skip("Linux-specific detection")

    fake = tmp_path / "charles"
    fake.write_text("#!/bin/sh\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.delenv("CHARLES_CLI_PATH", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path))
    config = Config()
    assert config.charles_cli_path == str(fake)


def test_chlsx_suffix_is_accepted_as_xml_source(tmp_path) -> None:
    path = tmp_path / "session.chlsx"
    path.write_text("<charles-session/>", encoding="utf-8")
    probe = probe_session_source(SessionSource(source_format=CaptureSourceFormat.XML, path=str(path)))
    assert probe.supported is True
    assert probe.suffix == ".chlsx"
    assert probe.warnings == []


def test_unknown_suffix_still_rejected(tmp_path) -> None:
    path = tmp_path / "session.yaml"
    path.write_text("nope", encoding="utf-8")
    probe = probe_session_source(SessionSource(source_format=CaptureSourceFormat.XML, path=str(path)))
    assert probe.supported is False
    assert any(w.startswith("unexpected_suffix") for w in probe.warnings)
