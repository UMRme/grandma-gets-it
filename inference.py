import os
from collections.abc import Iterable

import httpx
from openai import OpenAI
from PIL import Image
from dotenv import load_dotenv
from openai import APIError
from openai import BadRequestError

from prompts import SYSTEM_PROMPT, USER_PROMPT
from utils import (
    AnalysisResult,
    extract_json_block,
    infer_language_from_text,
    image_to_data_url,
    normalize_language,
    parse_openbmb_content,
    text_matches_language,
)

load_dotenv()


def _candidate_configs(base_url: str, model_name: str) -> list[tuple[str, str]]:
    fallbacks = [
        (base_url.rstrip("/"), model_name.strip()),
        ("http://35.203.155.71:8003/v1", "MiniCPM-V-4.6"),
        ("http://35.203.155.71:8002/v1", "MiniCPM-V-4.5"),
    ]
    seen = set()
    ordered = []
    for item in fallbacks:
        normalized = (item[0].rstrip("/"), item[1].strip())
        if not all(normalized) or normalized in seen:
            continue
        seen.add(normalized)
        ordered.append(normalized)
    return ordered


def _should_try_next_candidate(exc: Exception) -> bool:
    if isinstance(exc, BadRequestError):
        return True
    if isinstance(exc, APIError):
        status_code = getattr(exc, "status_code", None)
        return status_code in {400, 404, 415, 422, 500, 502, 503, 504}
    return False


def _build_messages(image: Image.Image) -> list[dict]:
    image_url = image_to_data_url(image)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": USER_PROMPT},
                {
                    "type": "image_url",
                    "image_url": {"url": image_url},
                },
            ],
        },
    ]


def _build_transcription_messages(image: Image.Image) -> list[dict]:
    image_url = image_to_data_url(image)
    return [
        {
            "role": "system",
            "content": "Read the visible text in the screenshot carefully. Return only the visible text with no explanation.",
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "Transcribe the main visible text from this screenshot. Return only the visible text.",
                },
                {
                    "type": "image_url",
                    "image_url": {"url": image_url},
                },
            ],
        },
    ]


def _build_client(api_key: str, base_url: str) -> OpenAI:
    return OpenAI(
        api_key=api_key,
        base_url=base_url,
        http_client=httpx.Client(timeout=120.0, trust_env=False),
    )


def _request_completion(client: OpenAI, model_name: str, messages: Iterable[dict]):
    return client.chat.completions.create(
        model=model_name,
        temperature=0.2,
        messages=list(messages),
    )


def _build_language_rewrite_messages(
    target_language: str,
    what_is_this: str,
    do_i_need_to_act: str,
    risk_warning: str,
) -> list[dict]:
    language_name = "Simplified Chinese" if target_language == "zh" else "English"
    return [
        {
            "role": "system",
            "content": (
                "You rewrite UI explanation text for older adults. "
                "Return valid JSON with exactly these keys: "
                "language, what_is_this, do_i_need_to_act, risk_warning."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Rewrite the following three fields into {language_name}. "
                "Keep the meaning, keep the tone calm and simple, and keep action steps practical. "
                "Return JSON only.\n\n"
                f"language: {target_language}\n"
                f"what_is_this: {what_is_this}\n"
                f"do_i_need_to_act: {do_i_need_to_act}\n"
                f"risk_warning: {risk_warning}"
            ),
        },
    ]


def _rewrite_result_language(
    client: OpenAI,
    model_name: str,
    target_language: str,
    parsed: dict,
) -> dict:
    response = _request_completion(
        client=client,
        model_name=model_name,
        messages=_build_language_rewrite_messages(
            target_language=target_language,
            what_is_this=parsed.get("what_is_this", "").strip(),
            do_i_need_to_act=parsed.get("do_i_need_to_act", "").strip(),
            risk_warning=parsed.get("risk_warning", "").strip(),
        ),
    )
    content = parse_openbmb_content(response.choices[0].message.content) or "{}"
    rewritten = extract_json_block(content)
    rewritten["language"] = target_language
    return rewritten


def analyze_with_model(image: Image.Image) -> AnalysisResult:
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")
    model_name = os.getenv("VISION_MODEL")

    if not api_key or not base_url:
        raise RuntimeError(
            "Missing API configuration. Please set OPENAI_API_KEY, OPENAI_BASE_URL, and VISION_MODEL."
        )
    if not model_name:
        raise RuntimeError(
            "Missing VISION_MODEL. Please set it in your .env or environment variables."
        )

    analysis_messages = _build_messages(image)
    transcription_messages = _build_transcription_messages(image)
    last_error = None
    response = None
    transcription_content = ""
    used_model_name = ""
    used_client = None

    for candidate_base_url, candidate_model_name in _candidate_configs(
        base_url, model_name
    ):
        try:
            client = _build_client(api_key=api_key, base_url=candidate_base_url)
            response = _request_completion(
                client=client,
                model_name=candidate_model_name,
                messages=analysis_messages,
            )
            transcription_response = _request_completion(
                client=client,
                model_name=candidate_model_name,
                messages=transcription_messages,
            )
            transcription_content = (
                parse_openbmb_content(transcription_response.choices[0].message.content)
                or ""
            )
            used_model_name = candidate_model_name
            used_client = client
            break
        except Exception as exc:
            last_error = exc
            if not _should_try_next_candidate(exc):
                raise

    if response is None:
        raise RuntimeError(
            "OpenBMB request failed for all known model/endpoints."
        ) from last_error

    content = parse_openbmb_content(response.choices[0].message.content) or "{}"
    parsed = extract_json_block(content)
    detected_language = infer_language_from_text(transcription_content)
    combined_fields = " ".join(
        [
            parsed.get("what_is_this", "").strip(),
            parsed.get("do_i_need_to_act", "").strip(),
            parsed.get("risk_warning", "").strip(),
        ]
    )
    if used_client and combined_fields and not text_matches_language(
        combined_fields, detected_language
    ):
        parsed = _rewrite_result_language(
            client=used_client,
            model_name=used_model_name,
            target_language=detected_language,
            parsed=parsed,
        )
    return AnalysisResult(
        language=normalize_language(detected_language or parsed.get("language", "en")),
        what_is_this=parsed.get("what_is_this", "").strip(),
        do_i_need_to_act=parsed.get("do_i_need_to_act", "").strip(),
        risk_warning=parsed.get("risk_warning", "").strip(),
    )
