import base64
from collections.abc import Iterable
import io
import json
import re
from dataclasses import dataclass

from PIL import Image


RISK_KEYWORDS = {
    "zh": [
        "\u9a8c\u8bc1\u7801",
        "\u8f6c\u8d26",
        "\u6c47\u6b3e",
        "\u4ed8\u6b3e",
        "\u652f\u4ed8",
        "\u94f6\u884c\u5361",
        "\u8d26\u6237\u5f02\u5e38",
        "\u8d26\u53f7\u5f02\u5e38",
        "\u70b9\u51fb\u94fe\u63a5",
        "\u7acb\u5373\u5904\u7406",
        "\u5bc6\u7801",
        "\u9000\u6b3e",
        "\u5ba2\u670d",
    ],
    "en": [
        "verification code",
        "bank account",
        "urgent",
        "suspended",
        "click the link",
        "transfer",
        "payment",
        "refund",
        "password",
        "security alert",
        "act now",
    ],
}


@dataclass
class AnalysisResult:
    language: str
    what_is_this: str
    do_i_need_to_act: str
    risk_warning: str


def get_ui_text(language: str) -> dict[str, str]:
    language_value = "Chinese" if language == "zh" else "English"
    return {
        "title": "Grandma Gets It",
        "subtitle": "Upload a phone screenshot. The app explains what it means, whether action is needed, and whether there may be risk.",
        "upload_label": "Upload Screenshot",
        "button": "Analyze Screenshot",
        "what": "What does this screen mean?",
        "action": "What should I do now?",
        "risk": "What should I be careful about?",
        "disclaimer": "Reminder: this tool helps people understand screens and notice possible warning signs. It does not guarantee scam detection. For money transfers, verification codes, or account decisions, please confirm with family or a trusted contact.",
        "empty": "Please upload a phone screenshot first.",
        "error": "Analysis failed. Please try again later or check whether the API settings are correct.",
        "language_label": "Detected language",
        "language_value": language_value,
    }


def image_to_data_url(image: Image.Image) -> str:
    rgb_image = image.convert("RGB")
    buffer = io.BytesIO()
    rgb_image.save(buffer, format="JPEG", quality=90)
    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{encoded}"


def normalize_language(value: str) -> str:
    value = (value or "").strip().lower()
    return "zh" if value.startswith("zh") else "en"


def extract_json_block(text: str) -> dict:
    text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        fenced_match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
        if fenced_match:
            return _load_json_lenient(fenced_match.group(1))

        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError("No JSON object found in model response.")
        return _load_json_lenient(match.group(0))


def _escape_newlines_inside_strings(text: str) -> str:
    result = []
    in_string = False
    escaped = False

    for char in text:
        if char == '"' and not escaped:
            in_string = not in_string
            result.append(char)
        elif char in "\r\n" and in_string:
            result.append("\\n")
        else:
            result.append(char)

        escaped = char == "\\" and not escaped
        if char != "\\":
            escaped = False

    return "".join(result)


def _load_json_lenient(text: str) -> dict:
    normalized = text.strip()
    normalized = normalized.replace("\u201c", '"').replace("\u201d", '"')
    normalized = normalized.replace("\u2018", "'").replace("\u2019", "'")
    normalized = _escape_newlines_inside_strings(normalized)
    normalized = re.sub(r",(\s*[}\]])", r"\1", normalized)

    try:
        return json.loads(normalized)
    except json.JSONDecodeError as exc:
        manual = _extract_fields_manually(normalized)
        if manual:
            return manual
        raise ValueError(f"Could not parse model JSON: {exc.msg}") from exc


def _strip_wrapping_quotes(text: str) -> str:
    value = (text or "").strip()
    value = re.sub(r"[,\s}]+$", "", value)
    if value.startswith(("\"", "'")):
        value = value[1:]
    if value.endswith(("\"", "'")):
        value = value[:-1]
    return value.strip().replace("\\n", "\n")


def _extract_fields_manually(text: str) -> dict:
    key_pattern = re.compile(
        r'"?(language|what_is_this|do_i_need_to_act|risk_warning)"?\s*:\s*',
        re.IGNORECASE,
    )
    matches = list(key_pattern.finditer(text))
    if not matches:
        return {}

    parsed = {}
    for index, match in enumerate(matches):
        key = match.group(1).lower()
        value_start = match.end()
        value_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        raw_value = text[value_start:value_end].strip()
        parsed[key] = _strip_wrapping_quotes(raw_value)

    required = {"language", "what_is_this", "do_i_need_to_act", "risk_warning"}
    if not required.issubset(parsed):
        return {}
    return parsed


def _clean_text(text: str) -> str:
    cleaned = re.sub(r"\n{3,}", "\n\n", (text or "").strip())
    cleaned = re.sub(r'^[\"\']+', "", cleaned)
    cleaned = re.sub(r'[\"\']+$', "", cleaned)
    cleaned = re.sub(r'[\"\'],\s*$', "", cleaned)
    return cleaned.strip()


def _contains_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text or ""))


def infer_language_from_text(text: str) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        return "en"
    return "zh" if _contains_cjk(cleaned) else "en"


def text_matches_language(text: str, language: str) -> bool:
    cleaned = (text or "").strip()
    if not cleaned:
        return False
    contains_cjk = _contains_cjk(cleaned)
    if language == "zh":
        return contains_cjk
    return not contains_cjk


def _looks_wrong_language(text: str, language: str) -> bool:
    cleaned = (text or "").strip()
    if not cleaned:
        return True

    contains_cjk = _contains_cjk(cleaned)
    if language == "zh":
        return not contains_cjk
    return contains_cjk


def _is_too_short_action(text: str, language: str) -> bool:
    normalized = (text or "").strip().lower()
    if not normalized:
        return True

    short_replies = {
        "yes",
        "no",
        "yes.",
        "no.",
        "not sure",
        "unknown",
        "n/a",
        "none",
        "\u662f",
        "\u5426",
        "\u9700\u8981",
        "\u4e0d\u9700\u8981",
        "\u4e0d\u7528",
        "\u4e0d\u6e05\u695a",
    }
    if normalized in short_replies:
        return True

    if language == "zh":
        return len(normalized) < 10
    return len(normalized) < 24


def _fallback_what_is_this(language: str) -> str:
    if language == "zh":
        return (
            "\u8fd9\u662f\u4e00\u5f20\u624b\u673a\u9875\u9762\u622a\u56fe\uff0c"
            "\u4f46\u76ee\u524d\u56fe\u7247\u91cc\u7684\u7ec6\u8282\u8fd8\u4e0d\u591f\u6e05\u695a\u3002"
            "\u5b83\u770b\u8d77\u6765\u50cf\u662f\u5728\u63d0\u793a\u4f60\u67e5\u770b\u4fe1\u606f\u3001"
            "\u786e\u8ba4\u64cd\u4f5c\uff0c\u6216\u8005\u51b3\u5b9a\u8981\u4e0d\u8981\u7ee7\u7eed\u3002"
        )

    return (
        "This is a phone screen screenshot, but some details are still unclear. "
        "It appears to be asking the person to read information, confirm something, or decide whether to continue."
    )


def _fallback_action(language: str, risky: bool) -> str:
    if language == "zh":
        if risky:
            return (
                "1. \u5148\u4e0d\u8981\u7740\u6025\u70b9\u94fe\u63a5\u3001\u70b9\u786e\u8ba4\uff0c\u6216\u8f93\u5165\u9a8c\u8bc1\u7801\u3001\u5bc6\u7801\u3001\u94f6\u884c\u5361\u4fe1\u606f\u3002\n"
                "2. \u5148\u770b\u4e00\u770b\u8fd9\u662f\u4e0d\u662f\u4f60\u81ea\u5df1\u521a\u521a\u4e3b\u52a8\u6253\u5f00\u7684\u9875\u9762\uff1b\u5982\u679c\u4e0d\u662f\uff0c\u5c31\u5148\u9000\u51fa\u6216\u653e\u7740\u4e0d\u52a8\u3002\n"
                "3. \u5982\u679c\u5b83\u63d0\u5230\u8f6c\u8d26\u3001\u6263\u8d39\u3001\u8d26\u53f7\u5f02\u5e38\u6216\u5ba2\u670d\uff0c\u8bf7\u5148\u627e\u5bb6\u4eba\u6216\u5b98\u65b9\u5ba2\u670d\u6838\u5b9e\u3002"
            )

        return (
            "1. \u5148\u628a\u8fd9\u9875\u5185\u5bb9\u6162\u6162\u770b\u5b8c\uff0c\u4e0d\u8981\u7740\u6025\u70b9\u786e\u8ba4\u3002\n"
            "2. \u5982\u679c\u8fd9\u662f\u4f60\u81ea\u5df1\u521a\u521a\u6253\u5f00\u7684\u6b63\u5e38\u9875\u9762\uff0c\u53ef\u4ee5\u6309\u9875\u9762\u63d0\u793a\u7ee7\u7eed\uff1b\u5982\u679c\u4e0d\u662f\uff0c\u5c31\u5148\u4e0d\u8981\u64cd\u4f5c\u3002\n"
            "3. \u5982\u679c\u540e\u9762\u51fa\u73b0\u8981\u94b1\u3001\u8981\u9a8c\u8bc1\u7801\u3001\u8981\u5bc6\u7801\u6216\u8981\u4e2a\u4eba\u4fe1\u606f\u7684\u5185\u5bb9\uff0c\u8bf7\u5148\u95ee\u5bb6\u4eba\u6216\u5b98\u65b9\u5ba2\u670d\u3002"
        )

    if risky:
        return (
            "1. Do not rush to tap links, confirm buttons, or enter codes, passwords, or bank details.\n"
            "2. Check whether this is a screen you opened on purpose. If not, leave it alone for now.\n"
            "3. If it mentions money, account problems, or customer service, confirm with family or the official company first."
        )

    return (
        "1. Read the screen slowly first and do not rush to tap anything.\n"
        "2. If this is a normal page you opened on purpose, you can follow the page instructions. If not, wait before acting.\n"
        "3. If it later asks for money, a code, a password, or personal information, confirm with family or the official company first."
    )


def _fallback_risk(language: str, risky: bool) -> str:
    if language == "zh":
        if risky:
            return (
                "\u8fd9\u7c7b\u9875\u9762\u8981\u7279\u522b\u5c0f\u5fc3\u3002"
                "\u53ea\u8981\u5b83\u5f00\u59cb\u8ba9\u4f60\u70b9\u94fe\u63a5\u3001\u8f93\u9a8c\u8bc1\u7801\u3001\u8f93\u5bc6\u7801\u3001\u8f6c\u8d26\uff0c"
                "\u5c31\u5148\u505c\u4e00\u4e0b\uff0c\u5148\u786e\u8ba4\u662f\u4e0d\u662f\u4f60\u81ea\u5df1\u4e3b\u52a8\u64cd\u4f5c\u7684\uff0c"
                "\u518d\u51b3\u5b9a\u8981\u4e0d\u8981\u7ee7\u7eed\u3002"
            )
        return (
            "\u76ee\u524d\u770b\u4e0d\u4e00\u5b9a\u6709\u95ee\u9898\uff0c"
            "\u4f46\u4e5f\u522b\u6025\u7740\u70b9\u786e\u8ba4\u3002"
            "\u53ea\u8981\u6d89\u53ca\u94b1\u3001\u9a8c\u8bc1\u7801\u3001\u5bc6\u7801\u6216\u4e2a\u4eba\u4fe1\u606f\uff0c\u5c31\u5148\u6838\u5b9e\u4e00\u4e0b\u3002"
        )

    if risky:
        return (
            "Be careful with this kind of screen. If it asks you to tap a link, enter a code, type a password, or send money, pause first and make sure it is really from a trusted source."
        )

    return (
        "This screen may be fine, but there is no need to rush. If it asks for money, a verification code, a password, or personal information, confirm first."
    )


def _finalize_result(result: AnalysisResult, risky: bool) -> AnalysisResult:
    language = normalize_language(result.language)
    what_is_this = _clean_text(result.what_is_this)
    do_i_need_to_act = _clean_text(result.do_i_need_to_act)
    risk_warning = _clean_text(result.risk_warning)

    if _looks_wrong_language(what_is_this, language):
        what_is_this = _fallback_what_is_this(language)

    if _is_too_short_action(do_i_need_to_act, language) or _looks_wrong_language(
        do_i_need_to_act, language
    ):
        do_i_need_to_act = _fallback_action(language, risky)

    if _looks_wrong_language(risk_warning, language):
        risk_warning = _fallback_risk(language, risky)

    return AnalysisResult(
        language=language,
        what_is_this=what_is_this,
        do_i_need_to_act=do_i_need_to_act,
        risk_warning=risk_warning,
    )


def strengthen_risk_warning(result: AnalysisResult) -> AnalysisResult:
    combined = " ".join(
        [result.what_is_this, result.do_i_need_to_act, result.risk_warning]
    ).lower()
    language = normalize_language(result.language)
    hits = [keyword for keyword in RISK_KEYWORDS[language] if keyword.lower() in combined]
    refined = _finalize_result(result, risky=bool(hits))

    if not hits:
        return refined

    if language == "zh":
        extra = (
            " \u8fd9\u7c7b\u9875\u9762\u5e38\u89c1\u4e8e\u9a8c\u8bc1\u7801\u3001\u8f6c\u8d26\u3001\u8d26\u53f7\u63d0\u9192\u6216\u50ac\u4fc3\u4f60\u5c3d\u5feb\u64cd\u4f5c\u7684\u573a\u666f\u3002"
            "\u5982\u679c\u4f60\u5fc3\u91cc\u6ca1\u5e95\uff0c\u5c31\u5148\u522b\u70b9\uff0c\u5148\u786e\u8ba4\u6765\u6e90\u3002"
        )
    else:
        extra = (
            " Screens like this are often related to codes, payments, account alerts, "
            "or pressure to act quickly, so it is safer to confirm the source first."
        )

    if extra.strip() in refined.risk_warning:
        return refined

    return AnalysisResult(
        language=language,
        what_is_this=refined.what_is_this,
        do_i_need_to_act=refined.do_i_need_to_act,
        risk_warning=refined.risk_warning.strip() + extra,
    )


def parse_openbmb_content(content) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, Iterable):
        text_parts = []
        for item in content:
            if isinstance(item, str):
                text_parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(str(item.get("text", "")))
            else:
                maybe_text = getattr(item, "text", None)
                if maybe_text:
                    text_parts.append(str(maybe_text))
        return "\n".join(part for part in text_parts if part).strip()

    return str(content or "").strip()
