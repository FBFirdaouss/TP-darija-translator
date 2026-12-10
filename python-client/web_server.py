import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import requests

import translator


WEB_DIRECTORY = Path(__file__).with_name("web")
MAX_REQUEST_SIZE = 1_000_000


class TranslatorWebHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        assets = {

            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
        }
        asset = assets.get(path)
        if asset is None:
            self.send_error(404)
            return

        file_name, content_type = asset
        content = (WEB_DIRECTORY / file_name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ("/api/translate", "/api/speak"):
            self.send_error(404)
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0 or content_length > MAX_REQUEST_SIZE:
                self._send_json({"error": "Taille de requête invalide."}, 400)
                return
            payload = json.loads(self.rfile.read(content_length))
        except (ValueError, json.JSONDecodeError):
            self._send_json({"error": "Le corps doit être un JSON valide."}, 400)
            return

        if not isinstance(payload, dict):
            self._send_json({"error": "Le corps JSON doit être un objet."}, 400)
            return

        text = payload.get("text")
        if not isinstance(text, str) or not text.strip():
            self._send_json({"error": "Saisissez un texte avant de continuer."}, 400)
            return

        try:
            if path == "/api/translate":
                self._send_json({"translatedText": translator.translate_text(text)})
                return

            provider = payload.get("provider")
            if provider not in (None, "edge", "gemini"):
                self._send_json({"error": "Fournisseur TTS non pris en charge."}, 400)
                return

            audio, extension = translator.fetch_speech(text, provider)
            content_type = "audio/wav" if extension == ".wav" else "audio/mpeg"
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(audio)))
            self.end_headers()
            self.wfile.write(audio)
        except ValueError as error:
            self._send_json({"error": str(error)}, 400)
        except (requests.RequestException, RuntimeError) as error:
            self._send_json({"error": str(error)}, 502)

    def _send_json(self, payload, status=200):
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def main():
    parser = argparse.ArgumentParser(description="Lance l’interface web Python Darija Translator.")
    parser.add_argument(
        "--host",
        default=os.environ.get("DARIJA_WEB_HOST", "127.0.0.1"),
        help="Adresse d’écoute (127.0.0.1 par défaut ; 0.0.0.0 pour le réseau local).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("DARIJA_WEB_PORT", "8000")),
        help="Port HTTP (8000 par défaut).",
    )
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), TranslatorWebHandler)
    display_host = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    print(f"Interface Python disponible sur http://{display_host}:{args.port}")
    if args.host in ("0.0.0.0", "::"):
        print("Serveur accessible sur le réseau local : utilisez l’adresse IP de cet ordinateur.")
    print("Appuyez sur Ctrl+C pour arrêter le serveur.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt du serveur web Python.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()