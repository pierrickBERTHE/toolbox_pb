"""
Unit tests for the image.func_image module
"""

# Imports standard
import sys
import json
import os
import subprocess
from types import ModuleType
from pathlib import Path
from unittest import mock
import pytest
from PIL import Image

# Add the toolbox_pb directory to sys.path for imports
sys.path.append(str(Path(__file__).resolve().parents[2] / "toolbox_pb"))

# Import the module to test
from toolbox_pb.core.image.func_image import (
    parse_defilor_extra_args,
    extract_pdf_images_to_files,
    get_image_size,
    build_scroll_expression,
    generate_image_defilor,
    load_background_remover,
    remove_image_background,
    reduce_image_for_screen,
)


class DummyProc:
    """Simple fake subprocess.Popen result for ffmpeg calls."""

    def __init__(self, returncode=0):
        self.returncode = returncode
        self.stdout = mock.MagicMock()

    def wait(self):
        return self.returncode


def test_parse_defilor_extra_args_defaults():
    """It should return default values when no args are provided."""
    args = parse_defilor_extra_args(None)
    assert args.height == 1080
    assert args.speed == 35.0
    assert args.fps == 60
    assert args.hold_start == 5.0
    assert args.hold_end == 5.0
    assert args.codec == "libx265"
    assert args.crf == 18


def test_load_background_remover_uses_withoutbg_open_weights(monkeypatch):
    """It should create the local remover through withoutbg's open weights API."""
    withoutbg_module = ModuleType("withoutbg")
    withoutbg_module.WithoutBG = mock.Mock()
    monkeypatch.setitem(sys.modules, "withoutbg", withoutbg_module)

    remover = load_background_remover()

    assert remover is withoutbg_module.WithoutBG.open_weights.return_value
    withoutbg_module.WithoutBG.open_weights.assert_called_once_with()


def test_load_background_remover_explains_missing_dependency(monkeypatch):
    """A missing withoutbg package should produce an actionable error."""
    monkeypatch.setitem(sys.modules, "withoutbg", None)

    with pytest.raises(
        RuntimeError, match="dépendance withoutbg est manquante"
    ):
        load_background_remover()


def test_parse_defilor_extra_args_custom_values():
    """It should parse all custom values correctly."""
    raw = "--height 720 --speed 50 --fps 30 --hold-start 2 --hold-end 3 --codec libx264 --crf 20"
    args = parse_defilor_extra_args(raw)
    assert args.height == 720
    assert args.speed == 50
    assert args.fps == 30
    assert args.hold_start == 2
    assert args.hold_end == 3
    assert args.codec == "libx264"
    assert args.crf == 20


def test_parse_defilor_extra_args_unknown_arg():
    """It should raise ValueError when unknown args are present."""
    with pytest.raises(ValueError, match="Unknown arguments"):
        parse_defilor_extra_args("--unknown 1")


def test_extract_pdf_images_to_files(tmp_path):
    """It should extract embedded PDF images to files with stable names."""
    # Create a dummy PDF file
    pdf = tmp_path / "scan.pdf"
    pdf.touch()
    output_dir = tmp_path / "rendered"

    # Build fake pypdf-like objects
    image = mock.Mock()
    image.name = "image.png"
    image.data = b"png-bytes"
    page = mock.Mock()
    page.images = [image]
    reader = mock.Mock()
    reader.pages = [page]
    reader_cls = mock.Mock(return_value=reader)

    # Mock the lazy pypdf import to avoid parsing a real PDF
    with mock.patch(
        "toolbox_pb.core.image.func_image._import_pypdf_dependency",
        return_value=reader_cls,
    ):
        extracted = extract_pdf_images_to_files(pdf, output_dir)

    # Assert
    assert extracted == [output_dir / "scan_page_001_image_001.png"]
    assert extracted[0].read_bytes() == b"png-bytes"
    reader_cls.assert_called_once_with(str(pdf))


def test_extract_pdf_images_to_files_without_images(tmp_path):
    """It should raise a clear error when pypdf finds no embedded image."""
    # Create a dummy PDF file
    pdf = tmp_path / "text.pdf"
    pdf.touch()

    # Build fake pypdf-like objects with no images
    page = mock.Mock()
    page.images = []
    reader = mock.Mock()
    reader.pages = [page]

    # Mock the lazy pypdf import to avoid parsing a real PDF
    with mock.patch(
        "toolbox_pb.core.image.func_image._import_pypdf_dependency",
        return_value=mock.Mock(return_value=reader),
    ):
        with pytest.raises(RuntimeError, match="Aucune image exploitable"):
            extract_pdf_images_to_files(pdf, tmp_path / "rendered")


def test_extract_pdf_images_to_files_validates_path_and_extension(tmp_path):
    """It should reject a missing file and a file that is not a PDF."""
    with pytest.raises(FileNotFoundError):
        extract_pdf_images_to_files(
            tmp_path / "missing.pdf", tmp_path / "rendered"
        )

    image = tmp_path / "photo.jpg"
    image.touch()
    with pytest.raises(ValueError, match="File is not a PDF"):
        extract_pdf_images_to_files(image, tmp_path / "rendered")


def test_get_image_size_missing_file(tmp_path):
    """It should raise FileNotFoundError for a missing image path."""
    missing = tmp_path / "missing.jpg"
    with pytest.raises(FileNotFoundError):
        get_image_size(missing)


def test_get_image_size_success(tmp_path):
    """It should parse width/height from ffprobe JSON output."""
    # Create a dummy image file
    image = tmp_path / "img.jpg"
    image.touch()

    # Mock subprocess.run to return a successful ffprobe output
    payload = {"streams": [{"width": 1920, "height": 1080}]}
    completed = subprocess.CompletedProcess(
        args=["ffprobe"],
        returncode=0,
        stdout=json.dumps(payload),
        stderr="",
    )
    with mock.patch(
        "toolbox_pb.core.image.func_image.subprocess.run",
        return_value=completed,
    ):
        width, height = get_image_size(image)

    # Assert the returned dimensions match the mocked output
    assert (width, height) == (1920, 1080)


def test_get_image_size_no_streams(tmp_path):
    """It should fail when ffprobe returns no streams."""
    # Create a dummy image file
    image = tmp_path / "img.jpg"
    image.touch()

    # Mock subprocess.run to return ffprobe output with no streams
    completed = subprocess.CompletedProcess(
        args=["ffprobe"],
        returncode=0,
        stdout=json.dumps({"streams": []}),
        stderr="",
    )
    with mock.patch(
        "toolbox_pb.core.image.func_image.subprocess.run",
        return_value=completed,
    ):
        with pytest.raises(RuntimeError, match="No image stream detected"):
            get_image_size(image)


def test_get_image_size_wraps_ffprobe_launch_and_process_errors(tmp_path):
    """It should provide useful errors when ffprobe cannot start or fails."""
    image = tmp_path / "img.jpg"
    image.touch()

    with (
        mock.patch(
            "toolbox_pb.core.image.func_image.subprocess.run",
            side_effect=FileNotFoundError,
        ),
        pytest.raises(RuntimeError, match="ffprobe not found"),
    ):
        get_image_size(image)

    process_error = subprocess.CalledProcessError(
        1, ["ffprobe"], output="", stderr="invalid image"
    )
    with (
        mock.patch(
            "toolbox_pb.core.image.func_image.subprocess.run",
            side_effect=process_error,
        ),
        pytest.raises(RuntimeError, match="invalid image"),
    ):
        get_image_size(image)


def test_get_image_size_rejects_missing_dimensions(tmp_path):
    """It should reject streams that do not include both dimensions."""
    image = tmp_path / "img.jpg"
    image.touch()
    completed = subprocess.CompletedProcess(
        args=["ffprobe"],
        returncode=0,
        stdout=json.dumps({"streams": [{"width": 1920}]}),
        stderr="",
    )

    with (
        mock.patch(
            "toolbox_pb.core.image.func_image.subprocess.run",
            return_value=completed,
        ),
        pytest.raises(RuntimeError, match="Invalid dimensions"),
    ):
        get_image_size(image)


def test_build_scroll_expression_no_travel():
    """It should keep y=0 and add 1s minimum body when no scroll is needed."""
    expr, total = build_scroll_expression(
        image_height=720,
        output_height=720,
        hold_start=2.0,
        hold_end=3.0,
        scroll_speed_px_s=40.0,
    )
    assert expr == "0"
    assert total == 6.0


def test_build_scroll_expression_with_travel():
    """It should build a piecewise expression and proper duration."""
    expr, total = build_scroll_expression(
        image_height=1080,
        output_height=720,
        hold_start=2.0,
        hold_end=3.0,
        scroll_speed_px_s=60.0,
    )
    assert "if(lt(t,2.0)" in expr
    assert total == 11.0


def test_generate_image_defilor_calls_ffmpeg_and_progress(tmp_path):
    """It should call ffmpeg and shared progress parser in nominal flow."""
    # Create a dummy image file
    image = tmp_path / "img.jpg"
    image.touch()
    output = tmp_path / "out.mp4"

    # Mock several functions to isolate the ffmpeg call and progress parsing
    fake_proc = DummyProc(returncode=0)
    with (
        mock.patch(
            "toolbox_pb.core.image.func_image.get_image_size",
            return_value=(1200, 2000),
        ),
        mock.patch(
            "toolbox_pb.core.image.func_image.consume_ffmpeg_progress",
            return_value=[],
        ),
        mock.patch(
            "toolbox_pb.core.image.func_image.subprocess.Popen",
            return_value=fake_proc,
        ) as popen_mock,
    ):
        # Act
        generate_image_defilor(
            image_path=image,
            output_path=output,
            output_height=1080,
            fps=60,
            scroll_speed_px_s=35.0,
            hold_start=1.0,
            hold_end=1.0,
            codec="libx265",
            crf=18,
        )

    # Assert
    popen_mock.assert_called_once()
    cmd = popen_mock.call_args.args[0]
    assert "ffmpeg" in cmd[0]
    assert "-progress" in cmd
    assert str(output) in cmd


@pytest.mark.parametrize(
    "kwargs, expected_message",
    [
        (
            {"output_height": 0, "fps": 60, "scroll_speed_px_s": 35.0},
            "output_height must be > 0",
        ),
        (
            {"output_height": 100, "fps": 0, "scroll_speed_px_s": 35.0},
            "fps must be > 0",
        ),
        (
            {"output_height": 100, "fps": 60, "scroll_speed_px_s": 0},
            "scroll_speed_px_s must be > 0",
        ),
    ],
)
def test_generate_image_defilor_validation_errors(
    tmp_path, kwargs, expected_message
):
    """It should fail fast on invalid numeric inputs."""
    image = tmp_path / "img.jpg"
    image.touch()
    output = tmp_path / "out.mp4"
    with mock.patch(
        "toolbox_pb.core.image.func_image.get_image_size",
        return_value=(800, 600),
    ):
        with pytest.raises(ValueError, match=expected_message):
            generate_image_defilor(
                image_path=image,
                output_path=output,
                hold_start=1.0,
                hold_end=1.0,
                codec="libx265",
                crf=18,
                **kwargs,
            )


def test_generate_image_defilor_height_larger_than_image(tmp_path):
    """It should reject output height larger than image height."""
    image = tmp_path / "img.jpg"
    image.touch()
    output = tmp_path / "out.mp4"
    with mock.patch(
        "toolbox_pb.core.image.func_image.get_image_size",
        return_value=(800, 600),
    ):
        with pytest.raises(ValueError, match="image height"):
            generate_image_defilor(
                image_path=image,
                output_path=output,
                output_height=700,
                fps=60,
                scroll_speed_px_s=35.0,
                hold_start=1.0,
                hold_end=1.0,
                codec="libx265",
                crf=18,
            )


def test_generate_image_defilor_raises_runtimeerror_on_ffmpeg_failure(
    tmp_path,
):
    """It should wrap ffmpeg process failure as RuntimeError."""
    # Create a dummy image file
    image = tmp_path / "img.jpg"
    image.touch()
    output = tmp_path / "out.mp4"

    # Mock several functions to simulate an ffmpeg failure with error messages
    fake_proc = DummyProc(returncode=1)
    with (
        mock.patch(
            "toolbox_pb.core.image.func_image.get_image_size",
            return_value=(1200, 2000),
        ),
        mock.patch(
            "toolbox_pb.core.image.func_image.consume_ffmpeg_progress",
            return_value=["error one", "error two"],
        ),
        mock.patch(
            "toolbox_pb.core.image.func_image.subprocess.Popen",
            return_value=fake_proc,
        ),
    ):
        with pytest.raises(RuntimeError, match="ffmpeg failed"):
            generate_image_defilor(
                image_path=image,
                output_path=output,
                output_height=1080,
                fps=60,
                scroll_speed_px_s=35.0,
                hold_start=1.0,
                hold_end=1.0,
                codec="libx265",
                crf=18,
            )


def test_reduce_image_for_screen_writes_smaller_png_and_keeps_dimensions(
    tmp_path,
):
    """It should keep the PNG format, dimensions and transparency."""
    source = tmp_path / "photo.png"
    output = tmp_path / "photo_compressed.png"
    Image.new("RGBA", (1000, 700), (24, 120, 220, 120)).save(source)
    source_mtime_ns = 1_700_000_000_123_456_789
    os.utime(source, ns=(source.stat().st_atime_ns, source_mtime_ns))
    stored_source_mtime_ns = source.stat().st_mtime_ns

    sizes = reduce_image_for_screen(source, output)

    assert sizes is not None
    assert sizes[1] < sizes[0]
    assert output.exists()
    assert output.stat().st_mtime_ns == stored_source_mtime_ns
    with Image.open(output) as result:
        assert result.format == "PNG"
        assert result.size == (1000, 700)
        assert result.mode == "RGBA"


def test_reduce_image_for_screen_discards_larger_candidate(tmp_path):
    """It should not leave a file behind when it cannot reduce the file."""
    source = tmp_path / "tiny.png"
    output = tmp_path / "tiny_compressed.png"
    Image.new("RGB", (1, 1), "red").save(source)

    result = reduce_image_for_screen(source, output)

    assert result is None
    assert not output.exists()


def test_remove_image_background_writes_transparent_png(tmp_path):
    """It should delegate to the loaded model and write a PNG result."""
    source = tmp_path / "photo.jpg"
    source.touch()
    os.utime(source, (1_600_000_000, 1_600_000_000))
    output = tmp_path / "result.png"
    result = mock.Mock(wraps=Image.new("RGBA", (2, 2)))
    remover = mock.Mock()
    remover.remove_background.return_value = result

    remove_image_background(source, output, remover)

    remover.remove_background.assert_called_once_with(str(source))
    result.save.assert_called_once_with(output, format="PNG")
    assert output.stat().st_mtime_ns == source.stat().st_mtime_ns


def test_remove_image_background_requires_png_output(tmp_path):
    """JPEG output would silently lose alpha transparency and is rejected."""
    source = tmp_path / "photo.jpg"
    source.touch()

    with pytest.raises(ValueError, match="format PNG"):
        remove_image_background(source, tmp_path / "result.jpg", mock.Mock())


def test_remove_image_background_validates_input_and_wraps_model_error(
    tmp_path,
):
    """It should reject missing images and turn model failures into a clear error."""
    with pytest.raises(FileNotFoundError):
        remove_image_background(
            tmp_path / "missing.jpg", tmp_path / "result.png", mock.Mock()
        )

    source = tmp_path / "photo.jpg"
    source.touch()
    remover = mock.Mock()
    remover.remove_background.side_effect = RuntimeError("model failure")

    with pytest.raises(
        RuntimeError, match="Impossible de supprimer l'arrière-plan"
    ):
        remove_image_background(source, tmp_path / "result.png", remover)


@pytest.mark.parametrize(
    "source_name, output_name, quality, expected_message",
    [
        ("photo.jpg", "result.jpg", -1, "quality must be between"),
        ("photo.gif", "result.gif", 95, "Unsupported image format"),
        ("photo.jpg", "result.png", 95, "output_path must keep"),
    ],
)
def test_reduce_image_for_screen_validates_arguments(
    tmp_path, source_name, output_name, quality, expected_message
):
    """It should reject invalid source format, output format, and quality."""
    source = tmp_path / source_name
    source.touch()

    with pytest.raises(ValueError, match=expected_message):
        reduce_image_for_screen(source, tmp_path / output_name, quality)


def test_reduce_image_for_screen_rejects_missing_source(tmp_path):
    """It should fail before attempting to process a nonexistent image."""
    with pytest.raises(FileNotFoundError):
        reduce_image_for_screen(
            tmp_path / "missing.jpg", tmp_path / "result.jpg"
        )
