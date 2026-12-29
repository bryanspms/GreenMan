from __future__ import annotations

import base64
import io
import shutil
import subprocess
from pathlib import Path

from assistant_policy import IMAGE_EXTENSIONS, MAX_IMAGE_BYTES, MAX_SCREENSHOT_DIMENSION
from desktop_applications import DesktopApplication

def read_system_status(
    sys_root: Path = Path("/sys"),
    *,
    which=shutil.which,
    run=subprocess.run,
) -> tuple[int | None, int | None]:
    cpu_readings: list[tuple[int, int]] = []

    def read_text(path: Path) -> str | None:
        try:
            return path.read_text(encoding="utf-8").strip()
        except OSError:
            return None

    for sensor in sorted((sys_root / "class/hwmon").glob("hwmon*")):
        name = (read_text(sensor / "name") or "").lower()
        for input_path in sorted(sensor.glob("temp*_input")):
            raw_value = read_text(input_path)
            if raw_value is None:
                continue
            try:
                temperature = round(int(raw_value) / 1000)
            except ValueError:
                continue
            label_path = input_path.with_name(
                input_path.name.removesuffix("_input") + "_label"
            )
            label = (read_text(label_path) or "").lower()
            reading = (temperature, 0 if "package" in label or "edge" in label else 1)
            if any(term in name or term in label for term in ("cpu", "coretemp", "k10temp", "zenpower", "tctl", "tdie")):
                cpu_readings.append(reading)

    for zone in sorted((sys_root / "class/thermal").glob("thermal_zone*")):
        zone_type = (read_text(zone / "type") or "").lower()
        raw_value = read_text(zone / "temp")
        if raw_value is None:
            continue
        try:
            temperature = round(int(raw_value) / 1000)
        except ValueError:
            continue
        reading = (temperature, 0)
        if "cpu" in zone_type:
            cpu_readings.append(reading)

    cpu = min(cpu_readings, key=lambda reading: reading[1])[0] if cpu_readings else None
    gpu_utilization = None

    nvidia_smi = which("nvidia-smi")
    if nvidia_smi:
        try:
            result = run(
                [
                    nvidia_smi,
                    "--query-gpu=utilization.gpu",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                check=True,
                text=True,
                timeout=1,
            )
            gpu_utilization = _parse_gpu_utilization(result.stdout)
        except (OSError, subprocess.SubprocessError):
            pass

    if gpu_utilization is None:
        utilization_paths = [
            *sorted((sys_root / "class/drm").glob("card*/device/gpu_busy_percent")),
            *sorted((sys_root / "class/drm").glob("card*/device/gt/gt*/gt*_busy_percent")),
        ]
        for utilization_path in utilization_paths:
            value = read_text(utilization_path)
            if value is not None:
                gpu_utilization = _parse_gpu_utilization(value)
                if gpu_utilization is not None:
                    break

    return cpu, gpu_utilization


def _parse_gpu_utilization(value: str) -> int | None:
    try:
        utilization = round(float(value.strip().splitlines()[0].rstrip("%")))
    except (IndexError, ValueError):
        return None
    return utilization if 0 <= utilization <= 100 else None


def read_gpu_temperature(sys_root: Path = Path("/sys")) -> int | None:
    """Read the AMD eGPU (amdgpu) edge temperature in Celsius from sysfs."""
    drm_root = sys_root / "class" / "drm"
    if not drm_root.is_dir():
        return None
    for card_dir in sorted(drm_root.glob("card[0-9]*")):
        hwmon_root = card_dir / "device" / "hwmon"
        if not hwmon_root.is_dir():
            continue
        for hwmon_dir in sorted(hwmon_root.glob("hwmon*")):
            name_file = hwmon_dir / "name"
            temp_file = hwmon_dir / "temp1_input"
            try:
                if name_file.read_text(encoding="utf-8").strip() == "amdgpu":
                    millidegrees = int(temp_file.read_text(encoding="utf-8").strip())
                    return millidegrees // 1000
            except (OSError, ValueError):
                continue
    return None

def load_dropped_image(path: Path) -> tuple[str, str]:
    if path.suffix.lower() not in IMAGE_EXTENSIONS:
        extensions = ", ".join(sorted(IMAGE_EXTENSIONS))
        raise ValueError(f"Image must use one of these formats: {extensions}.")
    if not path.is_file():
        raise ValueError("The dropped image is not a file.")
    with path.open("rb") as image_file:
        image = image_file.read(MAX_IMAGE_BYTES + 1)
    if len(image) > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds the 10 MB image limit.")
    return path.name, base64.b64encode(image).decode("ascii")


def read_cpu_counters(proc_stat_path: Path = Path("/proc/stat")) -> tuple[int, int] | None:
    try:
        cpu_line = next(
            line
            for line in proc_stat_path.read_text(encoding="utf-8").splitlines()
            if line.startswith("cpu ")
        )
        counters = [int(value) for value in cpu_line.split()[1:]]
    except (OSError, StopIteration, ValueError):
        return None
    if len(counters) < 4:
        return None
    total = sum(counters)
    idle = counters[3] + (counters[4] if len(counters) > 4 else 0)
    return total, idle


def calculate_cpu_utilization(
    previous: tuple[int, int] | None,
    current: tuple[int, int] | None,
) -> int | None:
    if previous is None or current is None:
        return None
    total_delta = current[0] - previous[0]
    idle_delta = current[1] - previous[1]
    if total_delta <= 0 or idle_delta < 0 or idle_delta > total_delta:
        return None
    return round((total_delta - idle_delta) / total_delta * 100)


def format_elapsed_time(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.1f} seconds"
    minutes, remaining_seconds = divmod(seconds, 60)
    return f"{int(minutes)} min {remaining_seconds:.1f} sec"


def format_request_history(entries: list[tuple[str, str]]) -> str:
    """Render (timestamp, request) pairs as a numbered, oldest-first log."""
    if not entries:
        return "No requests have been sent in this session yet."
    return "\n\n".join(
        f"{number}. [{timestamp}]\n{request}"
        for number, (timestamp, request) in enumerate(entries, start=1)
    )


def format_elapsed_timer(seconds: float) -> str:
    elapsed_seconds = max(0, int(seconds))
    minutes, seconds_remainder = divmod(elapsed_seconds, 60)
    return f"{minutes:02d}:{seconds_remainder:02d}"


def prepare_screenshot(encoded_image: str) -> tuple[str, tuple[int, int], tuple[int, int]]:
    try:
        image_bytes = base64.b64decode(encoded_image, validate=True)
        from PIL import Image

        with Image.open(io.BytesIO(image_bytes)) as image:
            source_size = image.size
            image.thumbnail(
                (MAX_SCREENSHOT_DIMENSION, MAX_SCREENSHOT_DIMENSION),
                Image.Resampling.LANCZOS,
            )
            image = image.convert("RGB")
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=85, optimize=True)
    except (OSError, ValueError) as error:
        raise RuntimeError(f"Could not prepare desktop screenshot: {error}") from error

    image_size = image.size
    return base64.b64encode(output.getvalue()).decode("ascii"), source_size, image_size


def prepare_study_screenshot(
    encoded_image: str,
    geometry: dict,
    stream_position: tuple[int, int] | None,
    stream_size: tuple[int, int] | None,
    label: str = "Pong",
) -> str:
    """Crop a portal screenshot to the study window frame (Pong or Chess)."""
    frame = geometry["frame"]
    monitor = geometry["monitor"]
    if stream_size is None or tuple(stream_size) != tuple(monitor[2:]):
        raise RuntimeError(f"Share the monitor containing the entire {label} window.")
    if stream_position is None:
        if geometry["monitor_count"] != 1:
            raise RuntimeError(
                "The portal did not identify the shared monitor. "
                f"{label} study requires "
                "monitor position information on multi-monitor desktops."
            )
        stream_position = tuple(monitor[:2])
    if tuple(stream_position) != tuple(monitor[:2]):
        raise RuntimeError(f"Share the monitor containing the entire {label} window.")
    x, y, width, height = frame
    mx, my, mw, mh = monitor
    if x < mx or y < my or x + width > mx + mw or y + height > my + mh:
        raise RuntimeError(f"Move the entire {label} window onto the shared monitor.")
    try:
        from PIL import Image

        with Image.open(io.BytesIO(base64.b64decode(encoded_image, validate=True))) as image:
            left = round((x - mx) * image.width / mw)
            top = round((y - my) * image.height / mh)
            right = round((x + width - mx) * image.width / mw)
            bottom = round((y + height - my) * image.height / mh)
            if left >= right or top >= bottom:
                raise RuntimeError(f"The {label} window is too small to capture.")
            image = image.crop((left, top, right, bottom)).convert("RGB")
            scale = MAX_SCREENSHOT_DIMENSION / max(image.size)
            image = image.resize(
                (max(1, round(image.width * scale)), max(1, round(image.height * scale))),
                Image.Resampling.LANCZOS,
            )
            output = io.BytesIO()
            image.save(output, format="PNG")
    except (OSError, ValueError) as error:
        raise RuntimeError(f"Could not prepare {label} screenshot: {error}") from error
    return base64.b64encode(output.getvalue()).decode("ascii")


def prepare_pong_screenshot(
    encoded_image: str,
    geometry: dict,
    stream_position: tuple[int, int] | None,
    stream_size: tuple[int, int] | None,
) -> str:
    return prepare_study_screenshot(
        encoded_image, geometry, stream_position, stream_size, "Pong"
    )


def prepare_chess_screenshot(
    encoded_image: str,
    geometry: dict,
    stream_position: tuple[int, int] | None,
    stream_size: tuple[int, int] | None,
) -> str:
    return prepare_study_screenshot(
        encoded_image, geometry, stream_position, stream_size, "Chess"
    )


def scale_screenshot_coordinates(
    x: int,
    y: int,
    image_size: tuple[int, int],
    source_size: tuple[int, int],
) -> tuple[int, int]:
    image_width, image_height = image_size
    source_width, source_height = source_size
    if image_width < 1 or image_height < 1 or source_width < 1 or source_height < 1:
        raise ValueError("Screenshot dimensions must be positive.")
    if not (0 <= x < image_width and 0 <= y < image_height):
        raise ValueError(
            f"Coordinates must be within the screenshot size {image_width}x{image_height}."
        )
    source_x = min(source_width - 1, round(x * source_width / image_width))
    source_y = min(source_height - 1, round(y * source_height / image_height))
    return source_x, source_y


def launched_window_present(
    application: DesktopApplication, windows: list[dict[str, str]]
) -> bool:
    stem = application.desktop_id.removesuffix(".desktop").casefold()
    name = application.name.casefold()
    for item in windows:
        owner = item["application"].casefold()
        if owner == name or owner == stem or stem.endswith("." + owner):
            return True
        if name in item["title"].casefold():
            return True
        # Apps may register under a short name (e.g. "obs" for "OBS Studio").
        if len(owner) >= 3 and (
            name.split()[0] == owner or owner in stem.split(".")
        ):
            return True
    return False


def point_within_window(
    point: tuple[int, int],
    source_size: tuple[int, int],
    window_bounds: tuple[int, int, int, int, int, int],
    padding: int = 40,
) -> bool:
    window_x, window_y, window_width, window_height, screen_width, screen_height = (
        window_bounds
    )
    source_width, source_height = source_size
    if min(window_width, window_height, screen_width, screen_height, source_width, source_height) < 1:
        raise ValueError("Window and screenshot dimensions must be positive.")
    scale_x = source_width / screen_width
    scale_y = source_height / screen_height
    left = round(window_x * scale_x) - round(padding * scale_x)
    top = round(window_y * scale_y) - round(padding * scale_y)
    right = round((window_x + window_width) * scale_x) + round(padding * scale_x)
    bottom = round((window_y + window_height) * scale_y) + round(padding * scale_y)
    x, y = point
    return left <= x < right and top <= y < bottom


def suggested_focus_coordinates(
    image_size: tuple[int, int],
    source_size: tuple[int, int],
    window_bounds: tuple[int, int, int, int, int, int],
    padding: int = 40,
) -> tuple[int, int] | None:
    window_x, window_y, window_width, _window_height, screen_width, screen_height = (
        window_bounds
    )
    source_width, source_height = source_size
    image_width, image_height = image_size
    if min(window_width, screen_width, screen_height, source_width, source_height) < 1:
        return None

    scale_x = source_width / screen_width
    scale_y = source_height / screen_height
    source_x = round((window_x + min(window_width // 2, padding + 10)) * scale_x)
    source_y = round((window_y - padding - 1) * scale_y)
    if not (0 <= source_x < source_width and 0 <= source_y < source_height):
        return None
    image_x = round(source_x * image_width / source_width)
    image_y = round(source_y * image_height / source_height)
    if not (0 <= image_x < image_width and 0 <= image_y < image_height):
        return None
    if point_within_window(
        (source_x, source_y),
        source_size,
        window_bounds,
        padding=padding,
    ):
        return None
    return image_x, image_y


