package ma.translator.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;

/**
 * Generates speech audio by invoking the project's {@code tts.py} script.
 * Supports Edge-TTS and Gemini TTS, and returns the audio bytes, MIME type,
 * and download filename.
 */
@Service
public class TtsService {

    @Value("${tts.provider:edge}")
    private String defaultProvider;

    /** Holds generated audio bytes and the metadata needed to return them. */
    public GeneratedAudio generateAudio(String text, String providerOverride) throws Exception {
        String provider = providerOverride == null || providerOverride.isBlank()
                ? defaultProvider
                : providerOverride;
        provider = provider.trim().toLowerCase(Locale.ROOT);
        if (!provider.equals("edge") && !provider.equals("gemini")) {
            throw new IllegalArgumentException("Provider must be 'edge' or 'gemini'");
        }

        String extension = provider.equals("gemini") ? ".wav" : ".mp3";
        String contentType = provider.equals("gemini") ? "audio/wav" : "audio/mpeg";

        Path projectPath = Path.of(System.getProperty("user.dir"));

        Path scriptPath = projectPath.resolve("tts.py");
        Path textPath = Files.createTempFile("darija-text-", ".txt");
        Path audioPath = Files.createTempFile("darija-", extension);

        try {
            Files.writeString(textPath, text, java.nio.charset.StandardCharsets.UTF_8);

            ProcessBuilder builder = new ProcessBuilder(
                    "python",
                    scriptPath.toString(),
                    textPath.toString(),
                    audioPath.toString(),
                    provider
            );

            builder.redirectErrorStream(true);

            Process process = builder.start();

            String output = new String(
                    process.getInputStream().readAllBytes(),
                    java.nio.charset.StandardCharsets.UTF_8
            );

            int exitCode = process.waitFor();

            if (exitCode != 0) {
                throw new IOException("TTS generation failed: " + output);
            }

            return new GeneratedAudio(
                    Files.readAllBytes(audioPath),
                    contentType,
                    "darija" + extension
            );

        } finally {
            Files.deleteIfExists(textPath);
            Files.deleteIfExists(audioPath);
        }
    }

    public record GeneratedAudio(byte[] content, String contentType, String fileName) {
    }
}
