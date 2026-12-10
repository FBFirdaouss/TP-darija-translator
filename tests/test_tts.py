import base64
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import tts


class GeminiTtsTests(unittest.TestCase):
    def test_generate_gemini_audio_writes_wav_and_sends_darija_instructions(self):
        audio = b"RIFF" + b"test wav data"
        response_body = {
            "steps": [{
                "type": "model_output",
                "content": [{
                    "type": "audio",
                    "data": base64.b64encode(audio).decode("ascii"),
                }],
            }]
        }
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(response_body).encode("utf-8")

        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "speech.wav"
            with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), \
                    patch.object(tts, "urlopen", return_value=response) as urlopen_mock:
                tts.generate_gemini_audio("السلام عليكم", str(output_path))

            self.assertEqual(audio, output_path.read_bytes())
            request = urlopen_mock.call_args.args[0]
            self.assertEqual(tts.GEMINI_INTERACTIONS_URL, request.full_url)
            self.assertEqual("test-key", request.get_header("X-goog-api-key"))
            payload = json.loads(request.data)
            self.assertEqual(tts.GEMINI_TTS_MODEL, payload["model"])
            text_input = payload["input"][0]["content"][0]
            self.assertIn("Moroccan Darija", text_input["annotations"][0]["style"])
            self.assertEqual("السلام عليكم", text_input["text"])
            self.assertEqual({"type": "audio"}, payload["response_format"])
            self.assertEqual(tts.GEMINI_TTS_VOICE,
                             payload["generation_config"]["speech_config"][0]["voice"])

    def test_generate_gemini_audio_requires_api_key(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            with self.assertRaisesRegex(RuntimeError, "GEMINI_API_KEY is not configured"):
                tts.generate_gemini_audio("السلام عليكم", "unused.wav")


if __name__ == "__main__":
    unittest.main()