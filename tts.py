import asyncio
import base64
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import edge_tts

GEMINI_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEMINI_TTS_MODEL = "gemini-3.8-flash-tts"
GEMINI_TTS_VOICE = "Kore"


async def generate_edge_audio(text, output_file):
    communicate = edge_tts.Communicate(text, "ar-MA-MounaNeural")
    await communicate.save(output_file)


def generate_gemini_audio(text, output_file):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    payload = {
        "model": GEMINI_TTS_MODEL,
        "input": [{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": text,
                "annotations": [{
                    "type": "speech_metadata",
                    "style": "Speak naturally in Moroccan Darija.",
                }],
            }],
        }],
        "response_format": {"type": "audio"},
        "generation_config": {
            "speech_config": [{"voice": GEMINI_TTS_VOICE}],
        },
    }
    request = Request(
        GEMINI_INTERACTIONS_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-goog-api-key": api_key,
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Gemini TTS request failed ({error.code}): {details}"
        ) from error

    audio_data = next((
        content.get("data")
        for step in result.get("steps", [])
        if step.get("type") == "model_output"
        for content in step.get("content", [])
        if content.get("type") == "audio" and content.get("data")
    ), None)
    if audio_data is None:
        raise RuntimeError("Gemini TTS response did not contain audio data")

    Path(output_file).write_bytes(base64.b64decode(audio_data, validate=True))


def main():
    if len(sys.argv) < 3:
        print("Text file and output audio path are required", file=sys.stderr)
        return 1

    text_file = Path(sys.argv[1])
    output_file = sys.argv[2]
    provider = sys.argv[3].strip().lower() if len(sys.argv) > 3 else "edge"
    text = text_file.read_text(encoding="utf-8")

    try:
        if provider == "edge":
            asyncio.run(generate_edge_audio(text, output_file))
        elif provider == "gemini":
            generate_gemini_audio(text, output_file)
        else:
            raise ValueError(f"Unsupported TTS provider: {provider}")
    except Exception as error:
        print(f"TTS generation error: {error}", file=sys.stderr)
        return 1

    print("Audio generated successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())