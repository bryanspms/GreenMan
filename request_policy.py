from __future__ import annotations

import json
import re


WORKSPACE_TEXT_TOOLS = frozenset(
    {"list_files", "read_file", "view_image", "write_file", "write_files", "run_command"}
)


def recover_workspace_text_tool_call(content: str, tools: list[dict]) -> dict | None:
    def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(value: str) -> None:
        raise ValueError(f"Invalid JSON constant: {value}")

    def matches_schema(value: object, schema: dict) -> bool:
        if schema.get("type") == "string":
            return isinstance(value, str)
        if schema.get("type") == "object":
            if not isinstance(value, dict):
                return False
            properties = schema.get("properties", {})
            required = schema.get("required", [])
            return (
                all(key in value for key in required)
                and all(
                    key in properties and matches_schema(item, properties[key])
                    for key, item in value.items()
                )
            )
        if schema.get("type") == "array":
            return (
                isinstance(value, list)
                and schema.get("minItems", 0) <= len(value)
                and len(value) <= schema.get("maxItems", len(value))
                and all(matches_schema(item, schema["items"]) for item in value)
            )
        return False

    raw_newlines = False
    try:
        parsed = json.loads(
            content, object_pairs_hook=unique_object, parse_constant=reject_constant
        )
    except (ValueError, RecursionError):
        inside_string = False
        escaped = False
        for character in content:
            if not inside_string:
                if character == '"':
                    inside_string = True
            elif escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                inside_string = False
            elif ord(character) < 32:
                if character not in "\r\n":
                    return None
                raw_newlines = True
        if not raw_newlines:
            return None
        try:
            parsed = json.loads(
                content, object_pairs_hook=unique_object,
                parse_constant=reject_constant, strict=False,
            )
        except (ValueError, RecursionError):
            return None
    if not isinstance(parsed, dict):
        return None
    if set(parsed) == {"function"} and isinstance(parsed["function"], dict):
        parsed = parsed["function"]
    if set(parsed) == {"name", "parameters"}:
        name, arguments = parsed["name"], parsed["parameters"]
    elif set(parsed) == {"name", "arguments"}:
        name, arguments = parsed["name"], parsed["arguments"]
    elif set(parsed) == {"tool", "arguments"}:
        name, arguments = parsed["tool"], parsed["arguments"]
    else:
        return None
    if not isinstance(name, str) or name not in WORKSPACE_TEXT_TOOLS:
        return None
    if raw_newlines and (
        name != "write_file"
        or not isinstance(arguments, dict)
        or not isinstance(arguments.get("path"), str)
        or "\n" in arguments["path"]
        or "\r" in arguments["path"]
    ):
        return None
    for tool in tools:
        function = tool.get("function", {})
        if function.get("name") == name and matches_schema(
            arguments, function.get("parameters", {})
        ):
            return {"function": {"name": name, "arguments": arguments}}
    return None


def recover_read_only_text_tool_calls(content: str, tools: list[dict]) -> list[dict]:
    """Recover leading read-only calls printed as text; ignore prose and stop at the first other call."""
    calls: list[dict] = []
    for line in content.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        call = recover_workspace_text_tool_call(line, tools)
        if call is None or call["function"]["name"] not in {"list_files", "read_file"}:
            break
        calls.append(call)
    return calls


def is_text_tool_call(content: str) -> bool:
    if re.search(r"<tool_call>\s*\{", content, re.IGNORECASE):
        return True

    def is_tool_object(value: object) -> bool:
        return isinstance(value, dict) and (
            (
                isinstance(value.get("name"), str)
                and (
                    isinstance(value.get("parameters"), dict)
                    or isinstance(value.get("arguments"), dict)
                )
            )
            or (
                isinstance(value.get("tool"), str)
                and isinstance(value.get("arguments"), dict)
            )
            or (
                isinstance(value.get("function"), dict)
                and isinstance(value["function"].get("name"), str)
            )
        )

    stripped = content.strip()
    decoder = json.JSONDecoder()
    candidates: list[object] = []
    if stripped:
        try:
            candidates.append(json.loads(stripped))
        except json.JSONDecodeError:
            pass
    for index, character in enumerate(stripped):
        if character != "{":
            continue
        try:
            value, _ = decoder.raw_decode(stripped[index:])
        except json.JSONDecodeError:
            continue
        candidates.append(value)
        if is_tool_object(value):
            return True

    if any(is_tool_object(value) for value in candidates):
        return True

    # Recognition is permissive only for known workspace tools; execution is not.
    permissive_decoder = json.JSONDecoder(strict=False)
    for index, character in enumerate(stripped):
        if character != "{":
            continue
        try:
            value, _ = permissive_decoder.raw_decode(stripped[index:])
        except json.JSONDecodeError:
            continue
        if not is_tool_object(value):
            continue
        function = value.get("function")
        name = (
            function.get("name") if isinstance(function, dict)
            else value.get("name", value.get("tool"))
        )
        if isinstance(name, str) and name in WORKSPACE_TEXT_TOOLS:
            return True

    normalized = " ".join(stripped.casefold().split())
    tool_result_claims = (
        "please wait for the tool call response",
        "tool call has returned",
        "function has returned the following response",
        "tool has returned the following response",
    )
    if any(claim in normalized for claim in tool_result_claims):
        return True
    return bool(
        re.search(
            r"\b(?:list_files|read_file|write_file|write_files|run_command|"
            r"take_screenshot|list_windows)\b.{0,160}\b(?:returned|response|result)\b",
            normalized,
        )
    )


def missing_desktop_steps(request: str, completed_tools: set[str]) -> list[str]:
    """Steps named in a multi-step request whose tool has not yet run."""
    text = request.casefold()
    missing = []
    if re.search(r"\bfocus\b", text) and not completed_tools & {
        "activate_window",
        "focus_window",
    }:
        missing.append("focus the target window (list_windows, then activate_window)")
    if re.search(
        r"\bpress\b|\bctrl\s*\+|\bshortcut\b|\bhotkey\b"
        r"|\bsend\b.*\b(?:key|enter|ctrl|alt|tab|return)\b",
        text,
    ):
        if "press_key" not in completed_tools:
            missing.append("press the key/shortcut (press_key)")
    if re.search(r"\b(type|add text|enter (?:the )?text|write|insert)\b", text):
        if "type_text" not in completed_tools:
            missing.append("type the text (type_text)")
    if re.search(r"\bwait\b", text) and "wait" not in completed_tools:
        missing.append("wait as requested (wait)")
    return missing


STEP_ACTION_TOOLS = frozenset(
    {
        "launch_application",
        "activate_window",
        "focus_window",
        "click",
        "type_text",
        "press_key",
        "wait",
        "close_window",
        "close_named_window",
    }
)


def required_workspace_tools(request: str, mode: str) -> set[str]:
    if mode not in {"Workspace files", "Coding project"}:
        return set()
    text = request.casefold()
    if not re.search(
        r"\b(?:look at|read|open|inspect|review|summarize|analyse|analyze|check)\b",
        text,
    ):
        return set()
    if re.search(
        r"\breadme(?:\.[a-z0-9_-]+)?\b"
        r"|(?:\b[\w-]+\.(?:md|txt|py|js|ts|tsx|jsx|json|toml|ya?ml|"
        r"css|html|qasm|qs|ipynb)\b)",
        text,
    ):
        return {"read_file", "view_image"}
    if re.search(r"\b(?:workspace|project|folder|directory|codebase|files)\b", text):
        return {"list_files", "read_file", "view_image"}
    return set()


def split_request_steps(request: str) -> list[tuple[int, int]]:
    """Character spans of each non-empty line of a multi-line request."""
    spans = []
    offset = 0
    for line in request.split("\n"):
        stripped = line.strip()
        if stripped:
            start = offset + line.index(stripped)
            spans.append((start, start + len(stripped)))
        offset += len(line) + 1
    return spans


def current_step_index(
    steps: list[str], start: int, tool: str, arguments: dict
) -> int:
    """Index of the step this tool call most likely performs, never before `start`."""
    if tool == "press_key":
        evidence = str(arguments.get("keys", ""))
    elif tool == "type_text":
        evidence = str(arguments.get("text", ""))
    elif tool in {"launch_application", "close_named_window"}:
        evidence = str(arguments.get("title_or_app") or arguments.get("name") or "")
    else:
        evidence = ""
    words = {
        word
        for word in re.findall(r"[a-z0-9@.]+", evidence.casefold())
        if len(word) > 1 or word.isdigit()
    }
    if tool in {"launch_application", "activate_window", "focus_window"}:
        keyword = "launch|open|focus|switch|activate|start"
    elif tool == "wait":
        keyword = "wait"
    elif tool in {"close_window", "close_named_window"}:
        keyword = "close"
    elif tool == "click":
        keyword = "click"
    else:
        keyword = ""
    best_index, best_score = start, 0
    for index in range(start, len(steps)):
        step = steps[index].casefold()
        score = sum(1 for word in words if word in step)
        if keyword and re.search(rf"\b(?:{keyword})", step):
            score += 1
        if score > best_score:
            best_index, best_score = index, score
    return best_index


def has_followup_action(request: str) -> bool:
    """True when a request asks for more than its first clause, e.g. 'open X and type Y'."""
    clauses = re.split(
        r"(?:[.;!?]\s+|\s+(?:and then|then|and)\s+)", request.strip().casefold()
    )
    return any(is_desktop_action_request(clause) for clause in clauses[1:])


def is_desktop_action_request(content: str) -> bool:
    request = content.strip().casefold()
    if not request or request.startswith(
        (
            "how do i ",
            "how can i ",
            "what does ",
            "what is ",
            "where is ",
            "why does ",
        )
    ):
        return False
    request = re.sub(
        r"^(?:(?:please|can you|could you|would you|will you)\s+)+",
        "",
        request,
    )
    return bool(
        re.search(
            r"\b(click|close|focus|launch|minimize|maximize|open|press|scroll|"
            r"select|switch|type|enter|move|create|add|new|save|delete|rename|"
            r"copy|paste|drag|toggle|enable|disable|start|stop|record|resize|"
            r"hide|show|navigate|go)\b",
            request,
        )
    )


