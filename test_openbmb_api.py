import json
import os

import httpx
from dotenv import load_dotenv


load_dotenv()


def main() -> None:
    api_key = os.getenv("OPENAI_API_KEY")
    configured_base_url = os.getenv("OPENAI_BASE_URL", "").rstrip("/")
    configured_model = os.getenv("VISION_MODEL", "").strip()

    if not api_key:
        raise RuntimeError("Missing OPENAI_API_KEY in .env")

    candidates = []
    for base_url, model in [
        (configured_base_url, configured_model),
        ("http://35.203.155.71:8003/v1", "MiniCPM-V-4.6"),
        ("http://35.203.155.71:8002/v1", "MiniCPM-V-4.5"),
    ]:
        if not base_url or not model:
            continue
        candidate = (base_url.rstrip("/"), model.strip())
        if candidate not in candidates:
            candidates.append(candidate)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    for base_url, model in candidates:
        url = f"{base_url}/chat/completions"
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "Hello"}],
            "temperature": 0.1,
        }

        print(f"TRYING: {url} | model={model}")
        response = httpx.post(
            url,
            headers=headers,
            json=payload,
            timeout=30.0,
            trust_env=False,
        )
        print("STATUS:", response.status_code)
        try:
            print(json.dumps(response.json(), ensure_ascii=False, indent=2))
        except Exception:
            print(response.text)

        if response.status_code != 401:
            return

    raise RuntimeError("All tested OpenBMB endpoints returned 401.")


if __name__ == "__main__":
    main()
