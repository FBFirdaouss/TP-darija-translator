from faster_whisper import WhisperModel
import sys

# Charger le modèle Whisper
model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

def transcribe_audio(audio_path):
    segments, info = model.transcribe(
        audio_path,
        language="en",
        beam_size=5
    )

    text = " ".join(segment.text.strip() for segment in segments)

    return text


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Audio file path is required", file=sys.stderr)
        sys.exit(1)

    try:
        result = transcribe_audio(sys.argv[1])
        print(result)

    except Exception as e:
        print(f"Transcription error: {e}", file=sys.stderr)
        sys.exit(1)
