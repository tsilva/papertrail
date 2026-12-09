from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from typer.testing import CliRunner

import main
from papertrail import gmail
from papertrail.config import ConfigError


def test_external_access_never_opens_store_or_token_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("GMAIL_ACCESS_TOKEN", "synthetic_placeholder")
    monkeypatch.setenv("GMAIL_EXPECTED_ACCOUNT", "reader@example.test")
    monkeypatch.setattr(
        gmail, "gmail_credential_store", lambda *_: pytest.fail("credential store opened")
    )
    service = MagicMock()
    service.users.return_value.getProfile.return_value.execute.return_value = {
        "emailAddress": "reader@example.test"
    }
    build = MagicMock(return_value=service)
    monkeypatch.setattr(gmail, "build", build)
    downloader = gmail.GmailDownloader(tmp_path / "client", tmp_path / "token", tmp_path / "out")
    assert downloader.authenticate()
    assert downloader.service is service
    assert build.call_args.kwargs["credentials"].refresh_token is None
    assert build.call_args.kwargs["cache_discovery"] is False
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "failure", ["empty", "missing-account", "wrong-account", "upstream", "reauthorize", "api"]
)
def test_external_failures_never_refresh_or_fall_back(failure, tmp_path, monkeypatch):
    monkeypatch.setenv("GMAIL_ACCESS_TOKEN", "" if failure == "empty" else "synthetic_placeholder")
    monkeypatch.setenv("GMAIL_EXPECTED_ACCOUNT", "reader@example.test")
    if failure == "missing-account":
        monkeypatch.delenv("GMAIL_EXPECTED_ACCOUNT")
    monkeypatch.setattr(gmail, "gmail_credential_store", lambda *_: pytest.fail("fallback"))
    service = MagicMock()
    service.users.return_value.getProfile.return_value.execute.return_value = {
        "emailAddress": "wrong@example.test"
    }
    if failure == "upstream":
        service.users.return_value.getProfile.return_value.execute.side_effect = RuntimeError(
            "synthetic-private-provider-value"
        )
    monkeypatch.setattr(gmail, "build", MagicMock(return_value=service))
    downloader = gmail.GmailDownloader(
        tmp_path / "client", tmp_path / "token", tmp_path / "out",
        settings={"api_service": "unreviewed"} if failure == "api" else {},
    )
    with pytest.raises(ConfigError) as caught:
        downloader.authenticate(reauthorize=failure == "reauthorize")
    assert "synthetic-private" not in str(caught.value)
    assert list(tmp_path.iterdir()) == []


def test_identity_command_does_not_create_profile_runtime_or_credential_directories(monkeypatch):
    monkeypatch.setattr(main, "_resolve_runtime", lambda *_args, **_kwargs: pytest.fail("runtime"))
    monkeypatch.setattr(main, "get_gmail_config_paths", lambda *_: pytest.fail("credential paths"))
    monkeypatch.setattr(main, "external_gmail_service", MagicMock())
    result = CliRunner().invoke(main.app, ["gmail-check"])
    assert result.exit_code == 0
    assert result.stdout.strip() == '{"ok": true, "read_only": true}'


def test_identity_command_requires_external_access_and_redacts_errors(monkeypatch):
    monkeypatch.delenv("GMAIL_ACCESS_TOKEN", raising=False)
    result = CliRunner().invoke(main.app, ["gmail-check"])
    assert result.exit_code == 1
    assert "details withheld" in result.output


def test_gmail_download_does_not_initialize_or_probe_the_llm_client(monkeypatch):
    runtime = SimpleNamespace(profile=SimpleNamespace(gmail=SimpleNamespace(default_months=2)))
    resolve = MagicMock(return_value=runtime)
    download = MagicMock()
    monkeypatch.setattr(main, "_resolve_runtime", resolve)
    monkeypatch.setattr(main.commands, "gmail", download)
    result = CliRunner().invoke(main.app, ["--profile", "synthetic", "gmail", "--months", "2"])
    assert result.exit_code == 0
    assert resolve.call_args.kwargs["enable_client"] is False
    assert resolve.call_args.kwargs["probe_api"] is False
    download.assert_called_once_with(runtime, months=2)
