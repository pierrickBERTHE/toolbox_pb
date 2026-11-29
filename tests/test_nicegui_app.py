"""Tests for the NiceGUI adapter without starting a web server."""

from dataclasses import replace
from pathlib import Path
import asyncio
import sys
from types import SimpleNamespace
from unittest import mock

import pytest

from toolbox_pb.core import events
from toolbox_pb.core.cancellation import ProcessingCancelled
from toolbox_pb.ui import nicegui_app


@pytest.mark.parametrize("connected", [True, False])
def test_local_launcher_stops_only_after_last_client(monkeypatch, connected):
    shutdown = mock.Mock()
    monkeypatch.setattr(nicegui_app.app, "shutdown", shutdown)
    monkeypatch.setattr(
        nicegui_app.Client, "instances", {"other": SimpleNamespace(has_socket_connection=connected)}
    )

    nicegui_app._shutdown_after_last_client(None)

    assert shutdown.call_count == (0 if connected else 1)


@pytest.fixture(autouse=True)
def isolate_docker_credentials(monkeypatch):
    """Never use the user's Docker credentials in interface tests."""
    monkeypatch.delenv("TOOLBOX_DOCKER_HUB_USERNAME", raising=False)
    monkeypatch.delenv("TOOLBOX_DOCKER_HUB_TOKEN", raising=False)
    monkeypatch.setattr(nicegui_app, "dotenv_values", lambda *a, **k: {})


def test_docker_credentials_load_local_env_without_interpolation(monkeypatch, tmp_path):
    from dotenv import dotenv_values

    (tmp_path / ".env").write_text(
        'TOOLBOX_DOCKER_HUB_USERNAME=test-user\n'
        'TOOLBOX_DOCKER_HUB_TOKEN="test-${literal}-token"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(nicegui_app, "PROJECT_DIR", tmp_path)
    monkeypatch.setattr(nicegui_app, "dotenv_values", dotenv_values)
    assert nicegui_app._docker_hub_credentials() == (
        "test-user", "test-${literal}-token"
    )
    monkeypatch.setenv("TOOLBOX_DOCKER_HUB_TOKEN", "environment-token")
    assert nicegui_app._docker_hub_credentials()[1] == "environment-token"


def test_recent_folder_entries_hides_gitkeep_and_sorts_by_modification(
    tmp_path,
):
    """The workspace preview hides markers and sorts visible files."""
    marker = tmp_path / ".gitkeep"
    older = tmp_path / "older.txt"
    newer = tmp_path / "newer.mp4"
    marker.write_text("", encoding="utf-8")
    older.write_text("old", encoding="utf-8")
    newer.write_text("new", encoding="utf-8")
    newer.touch()

    entries = nicegui_app._recent_folder_entries(tmp_path)

    assert [entry.name for entry in entries] == ["newer.mp4", "older.txt"]
    assert nicegui_app._recent_folder_entries(tmp_path / "missing") == []


def test_workspace_preview_shows_media_details_and_reuses_metadata(
    monkeypatch, tmp_path
):
    with nicegui_app.Image.new("RGB", (80, 60)) as image:
        image.save(tmp_path / "photo.png")
    (tmp_path / "clip.mp4").write_bytes(bytes(2000))
    (tmp_path / "broken.mp3").write_bytes(bytes(1000))
    def read_metadata(path, *, timeout):
        if path.suffix == ".mp3":
            raise RuntimeError("FFprobe could not read the file")
        return {
            "format": {"duration": "65.0"},
            "streams": [
                {
                    "codec_type": "video",
                    "width": 1920,
                    "height": 1080,
                    "avg_frame_rate": "30000/1001",
                    "codec_name": "h264",
                },
                {"codec_type": "audio", "codec_name": "aac"},
            ],
        }

    probe = mock.Mock(side_effect=read_metadata)
    monkeypatch.setattr(nicegui_app, "get_all_metadata", probe)
    count, rows = nicegui_app._workspace_folder_preview(tmp_path)
    details = {path.name: description for path, _, description in rows}
    assert count == 3
    assert details["photo.png"].endswith("80 × 60 px · PNG")
    assert details["clip.mp4"] == (
        "2.00 Ko · 1920 × 1080 px · 29.97 i/s · 0:01:05 · H264 · AAC"
    )
    assert details["broken.mp3"] == "1.00 Ko"

    assert nicegui_app._workspace_folder_preview(tmp_path) == (count, rows)
    assert probe.call_count == 2


def test_save_uploaded_file_awaits_nicegui_write_and_creates_destination(
    tmp_path,
):
    upload_file = mock.AsyncMock()
    destination = tmp_path / "input" / "source.mp4"

    async def save(path):
        path.write_bytes(b"complete upload")

    upload_file.save.side_effect = save

    asyncio.run(nicegui_app._save_uploaded_file(upload_file, destination))

    assert destination.parent.is_dir()
    assert destination.read_bytes() == b"complete upload"
    temporary = upload_file.save.await_args.args[0]
    assert temporary.parent == destination.parent
    assert temporary.name.endswith(".uploading")
    assert not temporary.exists()


def test_save_uploaded_file_removes_a_partial_copy_after_an_error(tmp_path):
    upload_file = mock.Mock()
    upload_file.save = mock.AsyncMock(side_effect=OSError("connection lost"))
    destination = tmp_path / "input" / "source.mp4"

    with pytest.raises(OSError, match="connection lost"):
        asyncio.run(nicegui_app._save_uploaded_file(upload_file, destination))

    assert not destination.exists()
    assert not list(destination.parent.glob("*.uploading"))


def test_clear_folder_content_preserves_gitkeep_and_removes_nested_content(
    tmp_path,
):
    """The destructive action never removes the repository marker."""
    (tmp_path / ".gitkeep").write_text("", encoding="utf-8")
    (tmp_path / "result.mp4").write_text("video", encoding="utf-8")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "child.txt").write_text("child", encoding="utf-8")

    removed = nicegui_app._clear_folder_content(tmp_path)

    assert removed == 2
    assert (tmp_path / ".gitkeep").is_file()
    assert list(tmp_path.iterdir()) == [tmp_path / ".gitkeep"]


def test_clear_folder_content_ignores_a_missing_workspace(tmp_path):
    assert nicegui_app._clear_folder_content(tmp_path / "missing") == 0


def test_tool_icons_match_all_declared_tool_specs():
    """All tool cards have the supplied project artwork."""
    assert len(nicegui_app.TOOLS) == 23
    assert all(
        nicegui_app._tool_icon(tool) is not None for tool in nicegui_app.TOOLS
    )


def test_resize_preview_recalculates_storage_when_resolution_changes(
    monkeypatch, tmp_path
):
    config = replace(nicegui_app.APP_CONFIG, INPUT_DIR=tmp_path)
    source = tmp_path / "clip.mp4"
    source.write_bytes(bytes(4096))
    (tmp_path / "photo.jpg").touch()
    monkeypatch.setattr(
        nicegui_app, "probe_video_dimensions", lambda _: (3840, 2160)
    )

    async def io_bound(fn, *args):
        return fn(*args)

    monkeypatch.setattr(nicegui_app.run, "io_bound", io_bound)
    controls = {}
    for name in ("select", "table"):
        def capture(
            *args, key=name, factory=getattr(nicegui_app.ui, name), **kwargs
        ):
            controls[key] = factory(*args, **kwargs)
            return controls[key]

        monkeypatch.setattr(nicegui_app.ui, name, capture)

    launch = mock.Mock()
    asyncio.run(nicegui_app._build_resize_preview(config, launch)())
    table = controls["table"]
    assert [row["name"] for row in table.rows] == ["clip.mp4"]
    assert table.rows[0]["target"] == "1920 × 1080"
    assert table.rows[0]["pixels"] == "-75.0 %"
    assert table.rows[0]["size"] == "4,1 Ko"
    assert table.rows[0]["estimate"] == "1,0 Ko"
    assert table.rows[0]["saving"] == "3,1 Ko économisés (75,0 %)"

    controls["select"].set_value("4K UHD (3840 × 2160)")
    assert table.rows[0]["target"] == "3840 × 2160"
    assert table.rows[0]["saving"] == "0 % de variation"
    launch.assert_not_called()


def test_cache_cleaner_runner_does_not_pass_runtime_config(monkeypatch):
    cleaner = mock.Mock()
    monkeypatch.setattr(nicegui_app, "cache_nettoyor", cleaner)
    tool = next(tool for tool in nicegui_app.TOOLS if tool.key == "cache_clean")

    tool.runner(nicegui_app.APP_CONFIG, None)

    cleaner.assert_called_once_with()


def test_environment_and_startup_reports_reuse_the_existing_diagnostics(
    monkeypatch,
):
    monkeypatch.setattr(
        nicegui_app.func_global_module, "get_git_version", lambda: "v-test"
    )
    monkeypatch.setattr(
        nicegui_app.func_global_module,
        "format_git_version",
        lambda version: f"Version : {version}",
    )
    monkeypatch.setattr(
        nicegui_app.func_global_module,
        "print_system_info",
        lambda: print("Python          : test"),
    )

    assert "Version : v-test" in nicegui_app._startup_report()
    assert nicegui_app._environment_report() == "Python          : test"


def test_docker_hub_update_check_compares_only_stable_version_tags(
    monkeypatch,
):
    monkeypatch.setenv("TOOLBOX_VERSION", "2.3.0")
    requests = []
    responses = iter(
        [
            {"token": "anonymous-read-token"},
            {"tags": ["latest", "2.2.9", "2.3.1", "2.4.0-rc.1"]},
        ]
    )

    def read_json(request):
        requests.append(request)
        return next(responses)

    monkeypatch.setattr(nicegui_app, "_read_json", read_json)

    status = nicegui_app._docker_hub_update_status()

    assert status.installed_version == "2.3.0"
    assert status.latest_version == "2.3.1"
    assert status.update_available is True
    assert "repository%3Apierrickberthe%2Ftoolbox-pb%3Apull" in requests[0].full_url
    assert requests[1].get_header("Authorization") == "Bearer anonymous-read-token"
    assert "Mise à jour disponible : 2.3.1" in nicegui_app._docker_hub_update_report(
        status
    )


def test_docker_hub_update_check_authenticates_for_a_private_repository(
    monkeypatch,
):
    monkeypatch.setenv("TOOLBOX_DOCKER_HUB_USERNAME", "pierrickberthe")
    monkeypatch.setenv("TOOLBOX_DOCKER_HUB_TOKEN", "read-only-token")
    requests = []
    responses = iter([{"token": "private-read-token"}, {"tags": ["1.0.0"]}])

    def read_json(request):
        requests.append(request)
        return next(responses)

    monkeypatch.setattr(nicegui_app, "_read_json", read_json)

    status = nicegui_app._docker_hub_update_status()

    assert status.latest_version == "1.0.0"
    assert "account=pierrickberthe" in requests[0].full_url
    assert requests[0].get_header("Authorization") == "Basic cGllcnJpY2tiZXJ0aGU6cmVhZC1vbmx5LXRva2Vu"
    assert requests[1].get_header("Authorization") == "Bearer private-read-token"


def test_docker_hub_update_check_requires_both_private_repo_credentials(monkeypatch):
    monkeypatch.setenv("TOOLBOX_DOCKER_HUB_USERNAME", "pierrickberthe")
    monkeypatch.delenv("TOOLBOX_DOCKER_HUB_TOKEN", raising=False)

    with pytest.raises(RuntimeError, match="à la fois"):
        nicegui_app._docker_hub_update_status()


def test_docker_hub_update_check_explains_rejected_private_repo_credentials(
    monkeypatch,
):
    monkeypatch.setenv("TOOLBOX_DOCKER_HUB_USERNAME", "pierrickberthe")
    monkeypatch.setenv("TOOLBOX_DOCKER_HUB_TOKEN", "read-only-token")
    response = mock.Mock()
    monkeypatch.setattr(
        nicegui_app,
        "_read_json",
        mock.Mock(side_effect=nicegui_app.HTTPError("url", 401, "", {}, response)),
    )

    with pytest.raises(RuntimeError, match="Accès refusé"):
        nicegui_app._docker_hub_update_status()


def test_docker_hub_update_check_has_a_safe_network_error(monkeypatch):
    monkeypatch.setattr(
        nicegui_app,
        "_read_json",
        mock.Mock(side_effect=nicegui_app.URLError("offline")),
    )

    with pytest.raises(RuntimeError, match="Impossible de vérifier Docker Hub"):
        nicegui_app._docker_hub_update_status()


def test_docker_hub_update_check_explains_a_blocked_windows_socket(monkeypatch):
    blocked_socket = PermissionError(10013, "accès interdit")
    monkeypatch.setattr(
        nicegui_app,
        "_read_json",
        mock.Mock(side_effect=nicegui_app.URLError(blocked_socket)),
    )

    with pytest.raises(RuntimeError, match="Connexion à Docker Hub bloquée"):
        nicegui_app._docker_hub_update_status()


@pytest.mark.parametrize("status_code", [401, 404])
def test_docker_hub_update_check_explains_private_or_missing_repo(
    monkeypatch, status_code
):
    response = mock.Mock()
    monkeypatch.setattr(
        nicegui_app,
        "_read_json",
        mock.Mock(side_effect=nicegui_app.HTTPError("url", status_code, "", {}, response)),
    )

    with pytest.raises(RuntimeError, match="introuvable ou privé"):
        nicegui_app._docker_hub_update_status()


@pytest.mark.parametrize(
    ("installed", "latest", "expected"),
    [
        ("2.3.0", "2.3.0", "dernière version"),
        ("development", "2.3.0", "Dernière version Docker Hub"),
        ("2.3.0", None, "Aucune version stable"),
    ],
)
def test_docker_hub_report_handles_equal_and_unversioned_images(
    installed, latest, expected
):
    status = nicegui_app.DockerHubUpdateStatus(installed, latest)

    assert expected in nicegui_app._docker_hub_update_report(status)


def test_runtime_config_applies_every_session_control():
    settings = {
        flag: SimpleNamespace(value=False)
        for flag in nicegui_app.SESSION_FLAGS
    }
    settings["LOG_TO_FILE"].value = True
    settings["AUDIO_COMPRESSOR_MP3_BITRATE_KBPS"] = SimpleNamespace(value=192)
    settings["LOG_LEVEL"] = SimpleNamespace(value="DEBUG")

    config = nicegui_app._runtime_config(settings)

    assert config.LOG_TO_FILE is True
    assert config.AUDIO_COMPRESSOR_MP3_BITRATE_KBPS == 192
    assert config.LOG_LEVEL == "DEBUG"


def test_open_folder_notifies_for_a_missing_path(monkeypatch, tmp_path):
    notify = mock.Mock()
    monkeypatch.setattr(nicegui_app.ui, "notify", notify)

    nicegui_app._open_folder(tmp_path / "missing")

    notify.assert_called_once()
    assert notify.call_args.kwargs["type"] == "negative"


def test_open_folder_starts_windows_explorer(monkeypatch, tmp_path):
    popen = mock.Mock()
    monkeypatch.setattr(nicegui_app.subprocess, "Popen", popen)

    nicegui_app._open_folder(tmp_path)

    popen.assert_called_once_with(["explorer", str(tmp_path)])


def test_data_segment_directory_can_be_opened_from_the_workspace(monkeypatch):
    popen = mock.Mock()
    monkeypatch.setattr(nicegui_app.subprocess, "Popen", popen)

    nicegui_app._open_folder(nicegui_app.APP_CONFIG.SEGMENT_DIR)

    popen.assert_called_once_with(
        ["explorer", str(nicegui_app.APP_CONFIG.SEGMENT_DIR)]
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", False),
        ("0", False),
        ("true", True),
        ("YES", True),
    ],
)
def test_development_reload_requires_an_explicit_environment_flag(
    monkeypatch, value, expected
):
    monkeypatch.setenv("TOOLBOX_RELOAD", value)

    assert nicegui_app._development_reload_enabled() is expected


def test_open_process_log_uses_notepad_plus_plus(monkeypatch, tmp_path):
    log_file = tmp_path / "process_log.txt"
    log_file.write_text("message", encoding="utf-8")
    notepad = tmp_path / "notepad++.exe"
    notepad.write_text("", encoding="utf-8")
    popen = mock.Mock()
    monkeypatch.setattr(
        nicegui_app,
        "APP_CONFIG",
        replace(nicegui_app.APP_CONFIG, LOG_DIR=tmp_path),
    )
    monkeypatch.setattr(nicegui_app, "NOTEPAD_PLUS_PLUS_PATHS", (notepad,))
    monkeypatch.setattr(nicegui_app.subprocess, "Popen", popen)

    nicegui_app._open_process_log()

    popen.assert_called_once_with([str(notepad), str(log_file)])


def test_open_process_log_notifies_when_no_log_or_notepad_is_available(
    monkeypatch, tmp_path
):
    notify = mock.Mock()
    monkeypatch.setattr(nicegui_app.ui, "notify", notify)
    monkeypatch.setattr(
        nicegui_app,
        "APP_CONFIG",
        replace(nicegui_app.APP_CONFIG, LOG_DIR=tmp_path),
    )

    nicegui_app._open_process_log()
    assert notify.call_args.kwargs["type"] == "warning"

    (tmp_path / "process_log.txt").write_text("message", encoding="utf-8")
    monkeypatch.setattr(nicegui_app, "NOTEPAD_PLUS_PLUS_PATHS", ())
    nicegui_app._open_process_log()
    assert notify.call_args.kwargs["type"] == "negative"


def test_export_output_files_copies_tree_and_rejects_its_own_folder(tmp_path):
    output = tmp_path / "output"
    output.mkdir()
    (output / ".gitkeep").write_text("", encoding="utf-8")
    nested = output / "nested"
    nested.mkdir()
    (nested / "result.txt").write_text("result", encoding="utf-8")
    destination = tmp_path / "export"
    destination.mkdir()

    assert nicegui_app._export_output_files(output, destination) == 1
    assert (destination / "nested" / "result.txt").read_text(
        encoding="utf-8"
    ) == "result"
    with pytest.raises(ValueError):
        nicegui_app._export_output_files(output, output)
    with pytest.raises(FileNotFoundError):
        nicegui_app._export_output_files(tmp_path / "missing", destination)


def test_select_export_folder_returns_the_selected_local_path(
    monkeypatch, tmp_path
):
    root = mock.Mock()
    tkinter = SimpleNamespace(
        Tk=lambda: root,
        filedialog=SimpleNamespace(
            askdirectory=lambda **_kwargs: str(tmp_path)
        ),
    )
    monkeypatch.setitem(sys.modules, "tkinter", tkinter)

    assert nicegui_app._select_export_folder(tmp_path) == tmp_path
    root.destroy.assert_called_once()


def test_queued_progress_reports_percentages_and_supports_iterables():
    job = nicegui_app.Job()
    progress = nicegui_app.QueuedProgress(
        job, [1, 2], desc="Copies", unit="fichier"
    )

    assert list(progress) == [1, 2]
    events = [
        job.events.get_nowait(),
        job.events.get_nowait(),
        job.events.get_nowait(),
    ]
    assert events[0] == (
        "progress",
        (
            0,
            "Copies — 0/2 fichier — écoulé : 00:00",
            "calcul en cours…",
            "00:00",
        ),
    )
    assert events[-1][1][0] == 100


def test_queued_progress_labels_ffmpeg_updates_as_blocks():
    job = nicegui_app.Job()
    progress = nicegui_app.QueuedProgress(
        job, total=44, desc="source.AVI", unit="s"
    )

    progress.update(21)

    assert job.events.get_nowait()[1][1] == (
        "source.AVI — 0/44 bloc — écoulé : 00:00"
    )
    assert job.events.get_nowait()[1][1] == (
        "source.AVI — 21/44 bloc — écoulé : 00:00"
    )


def test_queued_progress_uses_a_separate_channel_for_global_progress():
    job = nicegui_app.Job()
    progress = nicegui_app.QueuedProgress(
        job, total=4, desc="Progression globale", position=1
    )

    progress.update(2)

    assert job.events.get_nowait() == (
        "global_progress",
        (
            0,
            "Progression globale — 0/4 élément — écoulé : 00:00",
            "calcul en cours…",
            "00:00",
        ),
    )
    event, payload = job.events.get_nowait()
    assert event == "global_progress"
    assert payload[0] == 50


def test_queued_progress_estimates_remaining_time(monkeypatch):
    timestamps = iter((100.0, 100.0, 102.0))
    monkeypatch.setattr(nicegui_app, "perf_counter", lambda: next(timestamps))
    job = nicegui_app.Job()
    progress = nicegui_app.QueuedProgress(job, total=2)

    job.events.get_nowait()
    progress.update()

    assert job.events.get_nowait()[1][2] == "00:02"


def test_queued_progress_handles_unknown_totals_and_context_manager():
    job = nicegui_app.Job()

    with nicegui_app.QueuedProgress(
        job, iterable=(item for item in [1])
    ) as progress:
        assert list(progress) == [1]

    assert job.events.get_nowait()[1][0] == 0
    assert list(nicegui_app.QueuedProgress(job)) == []

    with nicegui_app.QueuedProgress(job, [1]) as completed:
        assert list(completed) == [1]


def test_video_encoder_runs_the_complementary_image_reducer(
    monkeypatch, tmp_path
):
    config = replace(nicegui_app.APP_CONFIG, INPUT_DIR=tmp_path)
    calls = []
    monkeypatch.setattr(
        nicegui_app,
        "video_encodor",
        lambda _cfg: calls.append("video") or False,
    )
    monkeypatch.setattr(
        nicegui_app,
        "image_reductor",
        lambda _cfg: calls.append("image") or False,
    )
    monkeypatch.setattr(
        nicegui_app,
        "find_files_by_extensions",
        lambda *_args: [tmp_path / "photo.jpg"],
    )

    assert nicegui_app._run_video_encodor_with_image_reductor(config) is False
    assert calls == ["video", "image"]

    calls.clear()
    monkeypatch.setattr(
        nicegui_app, "find_files_by_extensions", lambda *_args: []
    )
    assert nicegui_app._run_video_encodor_with_image_reductor(config) is False
    assert calls == ["video"]


def test_legacy_cli_launches_in_a_new_console(monkeypatch):
    popen = mock.Mock()
    monkeypatch.setattr(nicegui_app.subprocess, "Popen", popen)

    nicegui_app._launch_legacy_cli()

    assert popen.call_args.args[0] == (
        "cmd.exe",
        "/k",
        "poetry run python -m toolbox_pb.ui.cli",
    )
    assert popen.call_args.kwargs["cwd"] == nicegui_app.PROJECT_DIR


def test_run_job_forwards_core_messages_and_marks_completion(monkeypatch):
    monkeypatch.setattr(nicegui_app, "configure_file_logging", mock.Mock())
    job = nicegui_app.Job()

    def runner():
        events.emit("NiceGUI worker message")

    nicegui_app._run_job(job, "demo", runner, nicegui_app.APP_CONFIG)
    assert job.thread is not None
    job.thread.join(timeout=2)

    assert job.finished is True
    assert job.failed is False
    assert job.events.get_nowait() == ("log", "NiceGUI worker message\n")


def test_run_job_opens_output_after_success_when_enabled(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(nicegui_app, "configure_file_logging", mock.Mock())
    open_output = mock.Mock()
    monkeypatch.setattr(nicegui_app, "_open_folder_native", open_output)
    job = nicegui_app.Job()
    config = replace(
        nicegui_app.APP_CONFIG,
        OUTPUT_DIR=tmp_path,
        OPEN_OUTPUT_DIR_AFTER_TREATMENT=True,
    )

    nicegui_app._run_job(job, "demo", lambda: None, config)
    assert job.thread is not None
    job.thread.join(timeout=2)

    open_output.assert_called_once_with(tmp_path)


def test_run_job_parses_youtube_progress_and_reports_output_open_errors(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(nicegui_app, "configure_file_logging", mock.Mock())
    monkeypatch.setattr(
        nicegui_app,
        "_open_folder_native",
        mock.Mock(side_effect=OSError("blocked")),
    )
    job = nicegui_app.Job()
    config = replace(
        nicegui_app.APP_CONFIG,
        OUTPUT_DIR=tmp_path,
        OPEN_OUTPUT_DIR_AFTER_TREATMENT=True,
    )

    nicegui_app._run_job(
        job,
        "youtube",
        lambda: events.emit("[download] 42.5% of 10MiB"),
        config,
    )
    assert job.thread is not None
    job.thread.join(timeout=2)

    received = list(job.events.queue)
    assert (
        "progress",
        (42, "Téléchargement YouTube — 42.5 % — 10MiB"),
    ) in received
    assert any(
        "Impossible d’ouvrir OUTPUT" in message
        for event, message in received
        if event == "log"
    )


def test_run_job_marks_expected_cancellation(monkeypatch):
    monkeypatch.setattr(nicegui_app, "configure_file_logging", mock.Mock())
    job = nicegui_app.Job()

    nicegui_app._run_job(
        job,
        "cancelled",
        lambda: (_ for _ in ()).throw(ProcessingCancelled()),
        nicegui_app.APP_CONFIG,
    )
    assert job.thread is not None
    job.thread.join(timeout=2)

    assert job.finished is True
    assert job.failed is False
    event, message = job.events.get_nowait()
    assert event == "log"
    assert "arrêté" in message


def test_run_job_captures_an_unexpected_error(monkeypatch):
    monkeypatch.setattr(nicegui_app, "configure_file_logging", mock.Mock())
    job = nicegui_app.Job()

    nicegui_app._run_job(
        job,
        "broken",
        lambda: (_ for _ in ()).throw(RuntimeError("boom")),
        nicegui_app.APP_CONFIG,
    )
    assert job.thread is not None
    job.thread.join(timeout=2)

    assert job.finished is True
    assert job.failed is True
    assert job.error is not None and "RuntimeError: boom" in job.error


def test_job_active_reflects_the_worker_liveness():
    job = nicegui_app.Job()
    assert job.active is False

    job.thread = SimpleNamespace(is_alive=lambda: True)
    assert job.active is True


def test_page_builds_with_diagnostics_stubbed(monkeypatch):
    """Cover the page layout without opening a browser or probing FFmpeg."""
    monkeypatch.setattr(
        nicegui_app, "_startup_report", lambda: "Version : test"
    )
    monkeypatch.setattr(
        nicegui_app, "_environment_report", lambda: "Python : test"
    )

    nicegui_app.toolbox_page()


def test_page_builds_a_text_input_and_icon_fallback(monkeypatch):
    """A custom tool still renders when its artwork is not available."""
    text_tool = nicegui_app.ToolSpec(
        category="Vidéo",
        title="custom_tool",
        key="custom_tool",
        description="Test tool",
        before="Before",
        after="After",
        runner=lambda _config, _value: None,
        input_label="Custom value",
    )
    monkeypatch.setattr(nicegui_app, "TOOLS", (text_tool,))
    monkeypatch.setattr(nicegui_app, "_tool_icon", lambda _tool: None)
    monkeypatch.setattr(
        nicegui_app, "_startup_report", lambda: "Version : test"
    )
    monkeypatch.setattr(
        nicegui_app, "_environment_report", lambda: "Python : test"
    )

    nicegui_app.toolbox_page()
