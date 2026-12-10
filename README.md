# TP-darija-translator

A Darija (Moroccan Arabic) translation platform with speech synthesis and web, mobile, desktop, and Chrome extension clients.

## Features

- Translate English text into Moroccan Darija written in Arabic script through a Spring Boot REST API backed by Google Gemini.
- Generate spoken Darija audio with Edge-TTS by default or Gemini TTS as an alternative.
- Use the API from a Chrome Manifest V3 extension, a PHP web client, Python desktop and browser clients, or an Expo mobile app.
- Run a separate Faster-Whisper script to transcribe English audio locally. Voice transcription is not connected to an end-to-end voice-to-voice workflow.

## Project layout

| Path | Description |
| --- | --- |
| `src/`, `pom.xml` | Java 17 Spring Boot and Jersey API, with backend tests |
| `tts.py`, `speech/` | Text-to-speech integration and a separate speech transcription script |
| `chrome-extension/` | Chrome Manifest V3 extension |
| `php-client/` | PHP and cURL web client |
| `python-client/` | Tkinter desktop client and browser client |
| `mobile-client/` | React Native and Expo mobile client |
| `tests/` | Python tests for the standalone TTS utility |

## Requirements

- Java 17 or newer. The included Maven wrapper downloads and runs Maven.
- A Gemini API key, supplied through the `GEMINI_API_KEY` environment variable, for translation and Gemini TTS.
- Python 3 for the Python client and speech utilities. Install `edge-tts` to use the API's speech endpoint; install `faster-whisper` only to run the separate transcription script.
- PHP with the cURL extension for the PHP client.
- Node.js and npm for the Expo client.
- Chrome to load the browser extension.

  use case diagram :
  <img width="760" height="329" alt="image" src="https://github.com/user-attachments/assets/93d000a2-80a6-4ea5-ab53-de0b550965ae" />

  sequence diagrame :
  <img width="607" height="433" alt="image" src="https://github.com/user-attachments/assets/24d54a09-2aeb-46e0-9b38-9ab80b67c8f0" />

  class diagram :
  <img width="646" height="345" alt="image" src="https://github.com/user-attachments/assets/6efda777-968b-4308-b271-be0e6ec4e7ef" />

  deployement diagram : 
  <img width="959" height="359" alt="image" src="https://github.com/user-attachments/assets/5dbce2f1-4459-497c-a0c7-7f1f975f8407" />



## Start the API

From the project root in PowerShell, set the API key and start Spring Boot:

```powershell
$env:GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
.\mvnw.cmd spring-boot:run
```

The API listens on `http://localhost:8080`. For speech generation, install the Python dependency in the environment used by the `python` command:

```powershell
python -m pip install edge-tts
```

The default TTS provider is `edge`. To select Gemini TTS, set `TTS_PROVIDER` before starting the API; Gemini TTS also requires `GEMINI_API_KEY`:

```powershell
$env:TTS_PROVIDER = "gemini"
.\mvnw.cmd spring-boot:run
```

## API endpoints

All endpoints require HTTP Basic authentication except CORS `OPTIONS` preflight requests.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/translator/translate` | Translate JSON such as `{"text":"Hello"}`; the response contains `originalText` and `translatedText`. |
| `POST` | `/api/translator/speak` | Generate audio from JSON text. The optional `provider=edge` or `provider=gemini` query parameter selects the provider; Edge returns MP3 and Gemini returns WAV. |

For a local development request from PowerShell:

```powershell
$credential = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("admin:admin123"))
$headers = @{ Authorization = "Basic $credential" }
Invoke-RestMethod -Uri "http://localhost:8080/api/translator/translate" -Method Post -Headers $headers -ContentType "application/json" -Body '{"text":"Hello"}'
```

## Run the clients

### Chrome extension

Start the API, open Chrome's Extensions page, enable Developer mode, and choose **Load unpacked** with the `chrome-extension/` directory. The extension targets the local API at `http://localhost:8080`.

### PHP client

Install PHP with cURL enabled, then run this from the project root:

```powershell
php -S 127.0.0.1:8001 -t .\php-client
```

Open `http://127.0.0.1:8001/translator.php` in a browser.

### Python client

Install dependencies and start the desktop client:

```powershell
cd .\python-client
python -m pip install -r requirements.txt
python .\translator.py
```

To use the browser client instead, run `python .\web_server.py` from `python-client` and open `http://127.0.0.1:8000`. The client supports `DARIJA_API_BASE_URL`, `DARIJA_API_USERNAME`, and `DARIJA_API_PASSWORD` to override its API URL and credentials.

### Expo mobile client

Install dependencies and start Expo from `mobile-client`:

```powershell
cd .\mobile-client
npm install
npm run start -- --lan
```

Scan the QR code with Expo Go. The phone and computer hosting the API must be on the same network. For a different API host, set `EXPO_PUBLIC_API_BASE_URL` before starting Expo, for example:

```powershell
$env:EXPO_PUBLIC_API_BASE_URL = "http://192.168.1.20:8080/api/translator"
```

For browser testing on the same computer, run `npm run web`; the app uses `localhost` for the API in web mode.

## Optional speech transcription

The Faster-Whisper script transcribes English audio on the local machine; it is separate from the API and mobile app. Install its dependency and run it from the project root:

```powershell
python -m pip install faster-whisper
python .\speech\transcribe.py .\path\to\english-audio.wav
```

The first run downloads the `base` model.

## Security notes

- The repository contains the development credentials `admin` / `admin123`; they are also embedded in some clients. Do not use them in production.
- HTTP Basic over plain HTTP does not encrypt traffic. A production deployment needs HTTPS and server-managed credentials; credentials embedded in browser or mobile clients cannot be kept secret.
- Never commit a real Gemini API key. Keep it in the environment rather than source files or README examples. The root `.gitignore` excludes local `.env` files.
