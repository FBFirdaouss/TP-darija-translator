package ma.translator.service;

import com.google.genai.Client;
import com.google.genai.types.GenerateContentResponse;
import com.google.genai.types.HttpOptions;
import com.google.genai.types.HttpRetryOptions;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import com.google.genai.errors.ServerException;
import jakarta.ws.rs.WebApplicationException;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;
import java.util.Map;

/**
 * Uses the Gemini API to translate source text into natural Moroccan Darija.
 * The Gemini API key is supplied through application configuration.
 */
@Service
public class TranslatorService {

    private final Client client;

    public TranslatorService(@Value("${gemini.api.key}") String apiKey) {
        this.client = Client.builder()
                .apiKey(apiKey)
                .httpOptions(HttpOptions.builder()
                        .timeout(60_000)
                        .retryOptions(HttpRetryOptions.builder()
                                .attempts(1)
                                .build())
                        .build())
                .build();
    }

    public String translate(String text) {

        String prompt = """
            You are a professional Moroccan Darija translator.

            Translate the following text into natural Moroccan Darija.
            Use Arabic script (الدارجة المغربية).
            Preserve the original meaning.
            Do not translate into Modern Standard Arabic.
            Return only the translated text, without explanations.

            Text to translate:
            """ + text;

        try {
            GenerateContentResponse response =
                    client.models.generateContent(
                            "gemini-3.5-flash-lite",
                            prompt,
                            null
                    );

            return response.text().trim();

        } catch (ServerException e) {

            throw new WebApplicationException(
                    Response.status(Response.Status.SERVICE_UNAVAILABLE)
                            .type(MediaType.APPLICATION_JSON)
                            .entity(Map.of(
                                    "error", "Le service Gemini est temporairement indisponible.",
                                    "message", "Veuillez réessayer plus tard."
                            ))
                            .build()
            );
        }
    }
}