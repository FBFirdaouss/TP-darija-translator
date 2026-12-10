import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

import web_server


class TranslatorWebServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), web_server.TranslatorWebHandler)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.server_thread.join(timeout=2)

    def post_json(self, path, payload):
        request = Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        return urlopen(request)

    def test_homepage_is_served(self):
        with urlopen(self.base_url) as response:
            content = response.read().decode("utf-8")

        self.assertEqual(response.status, 200)
        self.assertIn("Darija Translator", content)
        self.assertIn("/app.js", content)

    def test_browser_assets_are_served(self):
        for path, expected_type in (
            ("/style.css", "text/css"),
            ("/app.js", "text/javascript"),
        ):
            with self.subTest(path=path), urlopen(f"{self.base_url}{path}") as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers.get_content_type(), expected_type)
                self.assertGreater(len(response.read()), 0)

    @patch("web_server.translator.translate_text", return_value="سلام")
    def test_translate_endpoint_returns_translation(self, translate_text):
        with self.post_json("/api/translate", {"text": "Hello"}) as response:
            payload = json.loads(response.read())

        self.assertEqual(payload, {"translatedText": "سلام"})
        translate_text.assert_called_once_with("Hello")

    @patch("web_server.translator.fetch_speech", return_value=(b"wav data", ".wav"))
    def test_speak_endpoint_returns_audio_and_provider(self, fetch_speech):
        with self.post_json(
            "/api/speak", {"text": "سلام", "provider": "gemini"}
        ) as response:
            audio = response.read()

        self.assertEqual(audio, b"wav data")
        self.assertEqual(response.headers.get_content_type(), "audio/wav")
        fetch_speech.assert_called_once_with("سلام", "gemini")

    def test_translate_endpoint_rejects_empty_text(self):
        with self.assertRaises(HTTPError) as error:
            self.post_json("/api/translate", {"text": "  "})

        http_error = error.exception
        try:
            self.assertEqual(http_error.code, 400)
            self.assertIn("texte", http_error.read().decode("utf-8"))
        finally:
            http_error.close()


if __name__ == "__main__":
    unittest.main()