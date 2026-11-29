"""Check output geometry and metadata with real video files."""

import json
import os
import shutil
import subprocess
from dataclasses import replace
from unittest import mock

import pytest

from toolbox_pb.core.config_global import APP_CONFIG
from toolbox_pb.core.video.main_video import video_resizor
from toolbox_pb.core.progress import use_progress_factory
from toolbox_pb.ui.nicegui_app import Job, QueuedProgress


def test_resizor_reports_total_progress_for_multiple_files(tmp_path, monkeypatch):
    cfg = replace(
        APP_CONFIG,
        INPUT_DIR=tmp_path / "input",
        OUTPUT_DIR=tmp_path / "output",
    )
    cfg.INPUT_DIR.mkdir()
    for name in ("first.mp4", "second.mp4"):
        (cfg.INPUT_DIR / name).write_bytes(b"source")
    monkeypatch.setattr(
        "toolbox_pb.core.video.main_video.func_vid.probe_video_dimensions",
        lambda _: (64, 48),
    )
    monkeypatch.setattr(
        "toolbox_pb.core.video.main_video.func_glob.build_video_processing_comment",
        mock.Mock(return_value="comment"),
    )

    def resize(_source, output, *_args):
        output.write_bytes(b"result")

    monkeypatch.setattr(
        "toolbox_pb.core.video.main_video.func_vid.resize_video_ffmpeg", resize
    )
    job = Job()
    with use_progress_factory(lambda *a, **kw: QueuedProgress(job, *a, **kw)):
        assert video_resizor(cfg, 32, 24) is False

    events = []
    while not job.events.empty():
        events.append(job.events.get_nowait())
    assert [
        payload[0] for kind, payload in events if kind == "global_progress"
    ] == [0, 50, 100]


@pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
    reason="FFmpeg and FFprobe are required",
)
@pytest.mark.parametrize(
    ("extension", "width", "height"),
    [("mp4", 1920, 1080), ("mkv", 3840, 2160), ("mp4", 360, 640),
     ("mp4", 32, 24)],
)
def test_video_resizor_writes_exact_frame_and_extends_processing_history(
    tmp_path, capsys, extension, width, height
):
    cfg = replace(
        APP_CONFIG,
        INPUT_DIR=tmp_path / "input",
        OUTPUT_DIR=tmp_path / "output",
        CODEC_VIDEO="libx264",
    )
    source = cfg.INPUT_DIR / "nested" / f"clip.{extension}"
    source.parent.mkdir(parents=True)
    subprocess.run(
        [
            "ffmpeg", "-v", "error",
            "-f", "lavfi", "-i", "color=red:s=64x48:r=5",
            "-f", "lavfi", "-i", "sine=frequency=440",
            "-t", "0.2", "-c:v", "libx264", "-c:a", "aac",
            "-metadata", "comment=toolbox_pb :\nn_1 : video_rotator",
            str(source),
        ],
        check=True, capture_output=True,
    )
    os.utime(source, (1_600_000_000, 1_600_000_000))

    assert video_resizor(cfg, width, height) is False
    output = cfg.OUTPUT_DIR / "nested" / f"clip_{width}x{height}.{extension}"
    assert output.stat().st_mtime_ns == source.stat().st_mtime_ns
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(output)],
        check=True, capture_output=True, encoding="utf-8",
    )
    metadata = json.loads(probe.stdout)
    video, audio = metadata["streams"]
    assert (video["width"], video["height"]) == (width, height)
    assert video["sample_aspect_ratio"] == "1:1"
    assert audio["codec_name"] == "aac"
    tags = {key.casefold(): value for key, value in metadata["format"]["tags"].items()}
    assert "n_1 : video_rotator" in tags["comment"]
    assert f"n_2 : video_resizor | Trame : {width} × {height} px" in tags["comment"]
    assert source.is_file()
    summary = capsys.readouterr().out
    if (width, height) == (32, 24):
        assert "Pixels par image : 3 072 → 768 (-2 304 px, -75.00 %)" in summary
    source_bytes = source.stat().st_size
    storage_change = 100 * (output.stat().st_size - source_bytes) / source_bytes
    assert f"({storage_change:+.2f} % de variation du poids du fichier)" in summary
