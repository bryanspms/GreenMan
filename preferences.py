from __future__ import annotations

import json
import os
from pathlib import Path

from assistant_policy import DEFAULT_MODEL, IMAGE_CONTEXT_TOKENS, SYSTEM_PROMPT, TOOL_MODES, resolve_image_context_tokens
from workspace import is_valid_workspace

DEFAULT_VOSK_MODEL = "vosk-model-small-en-us-0.15"

def preferences_path() -> Path:
    config_home = Path(
        os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")
    ).expanduser()
    return config_home / "local-green-man-assistant" / "preferences.json"


def piper_voice_directory() -> Path:
    data_home = Path(
        os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")
    ).expanduser()
    return data_home / "piper-voices"


def vosk_model_path() -> Path:
    data_home = Path(
        os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")
    ).expanduser()
    return data_home / DEFAULT_VOSK_MODEL


def list_piper_voice_models(directory: Path) -> tuple[list[Path], str | None]:
    try:
        models = sorted(
            (
                path
                for path in directory.iterdir()
                if path.is_file() and path.suffix.lower() == ".onnx"
            ),
            key=lambda path: path.name.casefold(),
        )
    except FileNotFoundError:
        return [], None
    except OSError as error:
        return [], f"Could not list Piper voices in {directory}: {error}"
    return models, None


def load_user_preferences(
    path: Path,
) -> tuple[Path | None, str, str, bool, Path | None, str, str | None]:
    try:
        preferences = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, "Questions only", DEFAULT_MODEL, False, None, SYSTEM_PROMPT, None
    except (OSError, json.JSONDecodeError) as error:
        return (
            None,
            "Questions only",
            DEFAULT_MODEL,
            False,
            None,
            SYSTEM_PROMPT,
            f"Could not load saved preferences: {error}",
        )
    if not isinstance(preferences, dict):
        return (
            None,
            "Questions only",
            DEFAULT_MODEL,
            False,
            None,
            SYSTEM_PROMPT,
            "Saved preferences are invalid; using defaults.",
        )

    mode = preferences.get("assistant_mode", "Questions only")
    if not isinstance(mode, str) or mode not in TOOL_MODES:
        mode = "Questions only"
    model = preferences.get("model", DEFAULT_MODEL)
    if not isinstance(model, str) or not model.strip():
        model = DEFAULT_MODEL
    voice_enabled = preferences.get("voice_enabled", False)
    if not isinstance(voice_enabled, bool):
        voice_enabled = False
    voice_model = preferences.get("voice_model")
    if not isinstance(voice_model, str) or not voice_model:
        voice_model_path = None
    else:
        voice_model_path = Path(voice_model).expanduser()
    system_prompt = preferences.get("system_prompt", SYSTEM_PROMPT)
    if not isinstance(system_prompt, str):
        system_prompt = SYSTEM_PROMPT

    workspace = preferences.get("workspace")
    if not isinstance(workspace, str) or not workspace:
        return None, mode, model, voice_enabled, voice_model_path, system_prompt, None
    try:
        resolved_workspace = Path(workspace).expanduser().resolve(strict=True)
    except (OSError, RuntimeError):
        return None, mode, model, voice_enabled, voice_model_path, system_prompt, None
    if not is_valid_workspace(resolved_workspace):
        return None, mode, model, voice_enabled, voice_model_path, system_prompt, None
    return (
        resolved_workspace,
        mode,
        model,
        voice_enabled,
        voice_model_path,
        system_prompt,
        None,
    )


def load_animations_preference(path: Path) -> bool:
    try:
        preferences = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return True
    value = preferences.get("animations_enabled", True) if isinstance(preferences, dict) else True
    return value if isinstance(value, bool) else True


def load_record_actions_preference(path: Path) -> bool:
    try:
        preferences = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    value = (
        preferences.get("record_approved_actions", False)
        if isinstance(preferences, dict)
        else False
    )
    return value if isinstance(value, bool) else False


def load_speech_volume_preference(path: Path) -> int:
    try:
        preferences = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 100
    value = (
        preferences.get("speech_volume", 100)
        if isinstance(preferences, dict)
        else 100
    )
    if isinstance(value, bool) or not isinstance(value, int):
        return 100
    return max(0, min(100, value))


def load_speech_speed_preference(path: Path) -> int:
    try:
        preferences = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 100
    value = preferences.get("speech_speed", 100) if isinstance(preferences, dict) else 100
    if isinstance(value, bool) or not isinstance(value, int):
        return 100
    return max(50, min(200, value))


def load_speech_pitch_preference(path: Path) -> int:
    try:
        preferences = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 100
    value = preferences.get("speech_pitch", 100) if isinstance(preferences, dict) else 100
    if isinstance(value, bool) or not isinstance(value, int):
        return 100
    return max(50, min(150, value))


def load_piper_voice_directory(
    path: Path, default_directory: Path | None = None
) -> tuple[Path, str | None]:
    default_directory = default_directory or piper_voice_directory()
    try:
        preferences = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default_directory, None
    if not isinstance(preferences, dict):
        return default_directory, None
    directory = preferences.get("piper_voice_directory")
    if directory is None:
        return default_directory, None
    if not isinstance(directory, str) or not directory.strip():
        return (
            default_directory,
            "Saved voice model folder is invalid; using the default.",
        )
    saved_directory = Path(directory).expanduser()
    if not saved_directory.is_dir():
        return saved_directory, f"Voice model folder is not available: {saved_directory}"
    return saved_directory, None


def save_user_preferences(
    path: Path,
    workspace: Path | None,
    mode: str,
    model: str = DEFAULT_MODEL,
    voice_enabled: bool = False,
    voice_model: Path | None = None,
    system_prompt: str = SYSTEM_PROMPT,
    animations_enabled: bool = True,
    piper_directory: Path | None = None,
    speech_volume: int = 100,
    speech_speed: int = 100,
    speech_pitch: int = 100,
    image_context_tokens: int = IMAGE_CONTEXT_TOKENS,
    record_approved_actions: bool = False,
) -> str | None:
    if mode not in TOOL_MODES:
        raise ValueError(f"Unknown assistant mode: {mode}")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Model name must be nonempty text.")
    if not isinstance(voice_enabled, bool):
        raise ValueError("Voice setting must be a boolean.")
    if voice_model is not None and not isinstance(voice_model, Path):
        raise ValueError("Voice model must be a filesystem path.")
    if piper_directory is not None and not isinstance(piper_directory, Path):
        raise ValueError("Voice model folder must be a filesystem path.")
    if not isinstance(system_prompt, str):
        raise ValueError("System prompt must be text.")
    if isinstance(speech_volume, bool) or not isinstance(speech_volume, int):
        raise ValueError("Speech volume must be an integer.")
    if not 0 <= speech_volume <= 100:
        raise ValueError("Speech volume must be between 0 and 100.")
    if isinstance(speech_speed, bool) or not isinstance(speech_speed, int):
        raise ValueError("Speech speed must be an integer.")
    if not 50 <= speech_speed <= 200:
        raise ValueError("Speech speed must be between 50 and 200.")
    if isinstance(speech_pitch, bool) or not isinstance(speech_pitch, int):
        raise ValueError("Speech pitch must be an integer.")
    if not 50 <= speech_pitch <= 150:
        raise ValueError("Speech pitch must be between 50 and 150.")
    image_context_tokens = resolve_image_context_tokens(image_context_tokens)
    if workspace is not None and not is_valid_workspace(workspace):
        workspace = None
    preferences = {
        "workspace": str(workspace.resolve()) if workspace is not None else None,
        "assistant_mode": mode,
        "model": model,
        "voice_enabled": voice_enabled,
        "voice_model": str(voice_model) if voice_model is not None else None,
        "system_prompt": system_prompt,
        "animations_enabled": animations_enabled,
        "piper_voice_directory": str(piper_directory) if piper_directory is not None else None,
        "speech_volume": speech_volume,
        "speech_speed": speech_speed,
        "speech_pitch": speech_pitch,
        "image_context_tokens": image_context_tokens,
        "record_approved_actions": record_approved_actions,
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(preferences, indent=2) + "\n", encoding="utf-8"
        )
    except OSError as error:
        return f"Could not save preferences: {error}"
    return None


