import os
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import ttk

import arabic_reshaper
import requests
from bidi.algorithm import get_display
from requests.auth import HTTPBasicAuth


API_BASE_URL = os.environ.get(
    "DARIJA_API_BASE_URL",
    "http://localhost:8080/api/translator",
).rstrip("/")
API_URL = f"{API_BASE_URL}/translate"
SPEAK_API_URL = f"{API_BASE_URL}/speak"
API_USERNAME = os.environ.get("DARIJA_API_USERNAME", "admin")
API_PASSWORD = os.environ.get("DARIJA_API_PASSWORD", "admin123")

BACKGROUND = "#f3f7f6"
CARD = "#ffffff"
TEXT = "#172b2a"
MUTED = "#687b79"
GREEN = "#147461"
GREEN_DARK = "#105d4f"
GREEN_LIGHT = "#e5f1ed"
BORDER = "#dce7e4"
ERROR = "#9b4540"


def _raise_for_api_error(response, action):
    if response.ok:
        return

    detail = response.text.strip()
    try:
        payload = response.json()
    except ValueError:
        payload = None

    if isinstance(payload, dict):
        detail = payload.get("message") or payload.get("error") or detail

    message = f"{action} (HTTP {response.status_code})"
    if detail:
        message += f" : {detail}"
    raise RuntimeError(message)


def translate_text(text):
    text = text.strip()
    if not text:
        raise ValueError("Saisissez un texte en anglais avant de traduire.")

    response = requests.post(
        API_URL,
        json={"text": text},
        auth=HTTPBasicAuth(API_USERNAME, API_PASSWORD),
        timeout=70,
    )
    _raise_for_api_error(response, "La traduction a échoué")

    try:
        payload = response.json()
    except ValueError as error:
        raise RuntimeError("L’API a renvoyé une réponse de traduction invalide.") from error

    translated_text = payload.get("translatedText") if isinstance(payload, dict) else None
    if not isinstance(translated_text, str) or not translated_text.strip():
        raise RuntimeError("La réponse de l’API ne contient pas de traduction.")
    return translated_text


def fetch_speech(text, provider=None):
    text = text.strip()
    if not text:
        raise ValueError("Aucune traduction à écouter.")

    params = {"provider": provider} if provider else None
    response = requests.post(
        SPEAK_API_URL,
        json={"text": text},
        params=params,
        auth=HTTPBasicAuth(API_USERNAME, API_PASSWORD),
        timeout=180,
    )
    _raise_for_api_error(response, "La génération audio a échoué")

    mime_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
    extensions = {"audio/mpeg": ".mp3", "audio/wav": ".wav"}
    if mime_type not in extensions:
        raise RuntimeError(f"Format audio non pris en charge : {mime_type or 'inconnu'}.")
    if not response.content:
        raise RuntimeError("L’API a renvoyé un fichier audio vide.")

    return response.content, extensions[mime_type]


def create_audio_file(text, provider=None):
    audio_content, extension = fetch_speech(text, provider)
    with tempfile.NamedTemporaryFile(
        prefix="darija-translation-",
        suffix=extension,
        delete=False,
    ) as audio_file:
        audio_file.write(audio_content)
        return audio_file.name


class TranslatorApp:
    def __init__(self, root):
        self.root = root
        self.translated_text = ""
        self.busy = False

        self.root.title("Darija Translator")
        self.root.geometry("900x790")
        self.root.minsize(720, 680)
        self.root.configure(bg=BACKGROUND)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

        self.style = ttk.Style(self.root)
        if "clam" in self.style.theme_names():
            self.style.theme_use("clam")
        self._configure_styles()
        self._build_interface()
        self._set_controls_state()

    def _configure_styles(self):
        self.style.configure(
            "Primary.TButton",
            background=GREEN,
            foreground=CARD,
            padding=(16, 11),
            borderwidth=0,
            font=("Segoe UI", 10, "bold"),
        )
        self.style.map(
            "Primary.TButton",
            background=[("active", GREEN_DARK), ("disabled", "#9aafa0")],
            foreground=[("disabled", CARD)],
        )
        self.style.configure(
            "Secondary.TButton",
            background=GREEN_LIGHT,
            foreground=GREEN,
            padding=(14, 11),
            borderwidth=0,
            font=("Segoe UI", 10, "bold"),
        )
        self.style.map("Secondary.TButton", background=[("active", "#d7ebe5")])
        self.style.configure(
            "Provider.TCombobox",
            padding=7,
            fieldbackground=CARD,
            background=CARD,
            foreground=TEXT,
        )

    def _build_interface(self):
        page = tk.Frame(self.root, bg=BACKGROUND, padx=38, pady=28)
        page.pack(fill="both", expand=True)

        header = tk.Frame(page, bg=BACKGROUND)
        header.pack(fill="x", pady=(0, 20))

        tk.Label(
            header,
            text="EN     →     الدارجة",
            bg=CARD,
            fg=GREEN,
            font=("Segoe UI", 12, "bold"),
            padx=14,
            pady=7,
            highlightbackground=BORDER,
            highlightthickness=1,
        ).pack()
        tk.Label(
            header,
            text="Darija Translator",
            bg=BACKGROUND,
            fg=TEXT,
            font=("Segoe UI", 27, "bold"),
        ).pack(pady=(13, 3))
        tk.Label(
            header,
            text="Traduisez l’anglais en darija marocaine et écoutez le résultat.",
            bg=BACKGROUND,
            fg=MUTED,
            font=("Segoe UI", 11),
        ).pack()

        input_card = self._create_card(page)
        tk.Label(
            input_card,
            text="Texte en anglais",
            bg=CARD,
            fg=GREEN,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", pady=(0, 10))
        self.input_box = tk.Text(
            input_card,
            height=5,
            wrap="word",
            undo=True,
            padx=13,
            pady=11,
            bg=CARD,
            fg=TEXT,
            insertbackground=GREEN,
            font=("Segoe UI", 11),
            relief="flat",
            highlightbackground=BORDER,
            highlightcolor=GREEN,
            highlightthickness=1,
        )
        self.input_box.pack(fill="x")

        input_actions = tk.Frame(input_card, bg=CARD)
        input_actions.pack(fill="x", pady=(14, 0))
        self.translate_button = ttk.Button(
            input_actions,
            text="Traduire",
            style="Primary.TButton",
            command=self._translate,
        )
        self.translate_button.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.clear_button = ttk.Button(
            input_actions,
            text="Effacer",
            style="Secondary.TButton",
            command=self._clear,
        )
        self.clear_button.pack(side="left")

        result_card = self._create_card(page)
        tk.Label(
            result_card,
            text="Traduction en darija marocaine",
            bg=CARD,
            fg=GREEN,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", pady=(0, 10))
        self.result_box = tk.Text(
            result_card,
            height=5,
            wrap="word",
            padx=13,
            pady=11,
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 18),
            relief="flat",
            highlightbackground=BORDER,
            highlightthickness=1,
            state="disabled",
        )
        self.result_box.tag_configure("arabic", justify="right")
        self.result_box.tag_configure("placeholder", foreground="#9aa9a6")
        self.result_box.pack(fill="x")
        self._set_result_text("")

        speech_actions = tk.Frame(result_card, bg=CARD)
        speech_actions.pack(fill="x", pady=(14, 0))
        tk.Label(
            speech_actions,
            text="Voix",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left", padx=(0, 8))
        self.provider_var = tk.StringVar(value="Par défaut du serveur")
        self.provider_values = {
            "Par défaut du serveur": None,
            "Edge-TTS": "edge",
            "Gemini TTS": "gemini",
        }
        self.provider_box = ttk.Combobox(
            speech_actions,
            textvariable=self.provider_var,
            values=tuple(self.provider_values),
            state="readonly",
            width=23,
            style="Provider.TCombobox",
        )
        self.provider_box.pack(side="left", padx=(0, 10))
        self.listen_button = ttk.Button(
            speech_actions,
            text="🔊  Écouter la traduction",
            style="Primary.TButton",
            command=self._speak,
        )
        self.listen_button.pack(side="right", fill="x", expand=True)

        self.copy_button = ttk.Button(
            result_card,
            text="Copier la traduction",
            style="Secondary.TButton",
            command=self._copy_translation,
        )
        self.copy_button.pack(anchor="e", pady=(10, 0))

        self.status_label = tk.Label(
            page,
            text="",
            bg=BACKGROUND,
            fg=MUTED,
            font=("Segoe UI", 10),
            wraplength=760,
            justify="left",
            anchor="w",
        )
        self.status_label.pack(fill="x", pady=(2, 0))
        tk.Label(
            page,
            text="Audio généré par le serveur et ouvert dans le lecteur par défaut.",
            bg=BACKGROUND,
            fg=MUTED,
            font=("Segoe UI", 9),
        ).pack(pady=(12, 0))

    @staticmethod
    def _create_card(parent):
        card = tk.Frame(
            parent,
            bg=CARD,
            padx=22,
            pady=20,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        card.pack(fill="x", pady=(0, 14))
        return card

    def _set_result_text(self, text):
        self.result_box.configure(state="normal")
        self.result_box.delete("1.0", "end")
        if text:
            shaped_text = get_display(arabic_reshaper.reshape(text))
            self.result_box.insert("1.0", shaped_text, "arabic")
        else:
            self.result_box.insert("1.0", "Votre traduction apparaîtra ici.", "placeholder")
        self.result_box.configure(state="disabled")

    def _set_controls_state(self):
        self.translate_button.configure(state="disabled" if self.busy else "normal")
        self.clear_button.configure(state="disabled" if self.busy else "normal")
        self.provider_box.configure(state="disabled" if self.busy else "readonly")
        listen_enabled = bool(self.translated_text) and not self.busy
        self.listen_button.configure(state="normal" if listen_enabled else "disabled")
        self.copy_button.configure(state="normal" if self.translated_text else "disabled")

    def _set_status(self, message, is_error=False):
        self.status_label.configure(text=message, fg=ERROR if is_error else MUTED)

    def _run_in_background(self, task, on_success, busy_message):
        self.busy = True
        self._set_controls_state()
        self._set_status(busy_message)

        def run_task():
            try:
                result = task()
            except Exception as error:
                try:
                    self.root.after(0, self._task_failed, error)
                except RuntimeError:
                    pass
            else:
                try:
                    self.root.after(0, self._task_succeeded, on_success, result)
                except RuntimeError:
                    pass

        threading.Thread(target=run_task, daemon=True).start()

    def _task_failed(self, error):
        self.busy = False
        self._set_controls_state()
        if isinstance(error, requests.RequestException):
            message = "Connexion à l’API impossible. Vérifiez que Spring Boot fonctionne sur le port 8080."
        else:
            message = str(error)
        self._set_status(message, is_error=True)

    def _task_succeeded(self, callback, result):
        self.busy = False
        self._set_controls_state()
        try:
            callback(result)
        except Exception as error:
            self._set_status(str(error), is_error=True)

    def _translate(self):
        text = self.input_box.get("1.0", "end-1c").strip()
        if not text:
            self._set_status("Saisissez un texte en anglais avant de traduire.", is_error=True)
            return

        self.translated_text = ""
        self._set_result_text("")
        self._set_controls_state()
        self._run_in_background(
            lambda: translate_text(text),
            self._translation_succeeded,
            "Traduction en cours…",
        )

    def _translation_succeeded(self, translated_text):
        self.translated_text = translated_text
        self._set_result_text(translated_text)
        self._set_controls_state()
        self._set_status("Traduction terminée.")

    def _speak(self):
        if not self.translated_text:
            self._set_status("Aucune traduction à écouter.", is_error=True)
            return

        provider = self.provider_values[self.provider_var.get()]
        self._run_in_background(
            lambda: create_audio_file(self.translated_text, provider),
            self._play_audio_file,
            "Génération de la voix en cours…",
        )

    def _play_audio_file(self, audio_path):
        if sys.platform == "win32":
            os.startfile(audio_path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", audio_path])
        else:
            subprocess.Popen(["xdg-open", audio_path])
        self._set_status("Audio prêt : lecture ouverte dans le lecteur par défaut.")

    def _copy_translation(self):
        if not self.translated_text:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.translated_text)
        self._set_status("Traduction copiée dans le presse-papiers.")

    def _clear(self):
        self.input_box.delete("1.0", "end")
        self.translated_text = ""
        self._set_result_text("")
        self._set_controls_state()
        self._set_status("")


def main():
    root = tk.Tk()
    TranslatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
