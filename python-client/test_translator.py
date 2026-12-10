import unittest
from unittest.mock import Mock, patch

import translator


class TranslatorApiTests(unittest.TestCase):
    @patch("translator.requests.post")
    def test_translate_text_returns_translation(self, post):
        response = Mock(ok=True, status_code=200)
        response.json.return_value = {"originalText": "Hello", "translatedText": "سلام"}
        post.return_value = response

        result = translator.translate_text(" Hello ")

        self.assertEqual(result, "سلام")
        self.assertEqual(post.call_args.args[0], translator.API_URL)
        self.assertEqual(post.call_args.kwargs["json"], {"text": "Hello"})
        self.assertEqual(post.call_args.kwargs["timeout"], 70)

    @patch("translator.requests.post")
    def test_translate_text_rejects_empty_input_without_request(self, post):
        with self.assertRaisesRegex(ValueError, "Saisissez un texte"):
            translator.translate_text("  ")

        post.assert_not_called()

    @patch("translator.requests.post")
    def test_translate_text_reports_http_error(self, post):
        response = Mock(ok=False, status_code=401, text="Unauthorized")
        response.json.side_effect = ValueError
        post.return_value = response

        with self.assertRaisesRegex(RuntimeError, "HTTP 401.*Unauthorized"):
            translator.translate_text("Hello")

    @patch("translator.requests.post")
    def test_fetch_speech_accepts_wav_and_provider_override(self, post):
        response = Mock(ok=True, status_code=200, content=b"wav bytes")
        response.headers = {"Content-Type": "audio/wav; charset=UTF-8"}
        post.return_value = response

        audio, extension = translator.fetch_speech("سلام", "gemini")

        self.assertEqual(audio, b"wav bytes")
        self.assertEqual(extension, ".wav")
        self.assertEqual(post.call_args.kwargs["params"], {"provider": "gemini"})
        self.assertEqual(post.call_args.kwargs["timeout"], 180)

    @patch("translator.requests.post")
    def test_fetch_speech_accepts_default_edge_mp3(self, post):
        response = Mock(ok=True, status_code=200, content=b"mp3 bytes")
        response.headers = {"Content-Type": "audio/mpeg"}
        post.return_value = response

        audio, extension = translator.fetch_speech("سلام")

        self.assertEqual(audio, b"mp3 bytes")
        self.assertEqual(extension, ".mp3")
        self.assertIsNone(post.call_args.kwargs["params"])

    @patch("translator.requests.post")
    def test_fetch_speech_rejects_unsupported_content_type(self, post):
        response = Mock(ok=True, status_code=200, content=b"not audio")
        response.headers = {"Content-Type": "text/plain"}
        post.return_value = response

        with self.assertRaisesRegex(RuntimeError, "Format audio non pris en charge"):
            translator.fetch_speech("سلام")


if __name__ == "__main__":
    unittest.main()