package ma.translator.resource;

import ma.translator.dto.TranslationRequest;
import ma.translator.dto.TranslationResponse;
import ma.translator.service.TranslatorService;
import ma.translator.service.TtsService;

import jakarta.ws.rs.*;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;

import org.springframework.stereotype.Component;
/**
 * `TranslatorResource` defines the base path `/api/translator`.
 *
 * Defines the translator REST endpoints for text translation and
 * text-to-speech. Validates requests and delegates processing to the
 * translation and TTS services.
 *
 */
@Component
@Path("/api/translator")
public class TranslatorResource {

    private final TranslatorService translatorService;
    private final TtsService ttsService;

    public TranslatorResource(
            TranslatorService translatorService,
            TtsService ttsService) {
        this.translatorService = translatorService;
        this.ttsService = ttsService;
    }
    /** Translates the submitted text into Moroccan Darija and returns JSON.
     * The `translate` method handles `POST /api/translator/translate`,
     * accepts JSON, and returns JSON. It checks that the text is not empty,
     * then asks `TranslatorService` to translate it.
     * POST /api/translator/speak` asks for audio.
     * `JerseyConfig` registers the REST resources. */
    @POST
    @Path("/translate")
    @Consumes(MediaType.APPLICATION_JSON)
    @Produces(MediaType.APPLICATION_JSON)
    public Response translate(TranslationRequest request) {

        if (request == null || request.getText() == null
                || request.getText().isBlank()) {

            return Response.status(Response.Status.BAD_REQUEST)
                    .entity("Text must not be empty")
                    .build();
        }

        String translatedText =
                translatorService.translate(request.getText());

        TranslationResponse result = new TranslationResponse(
                request.getText(),
                translatedText
        );

        return Response.ok(result).build();
    }

    /** Generates speech audio for the submitted text using the selected provider. */
    @POST
    @Path("/speak")
    @Consumes(MediaType.APPLICATION_JSON)
    @Produces({"audio/mpeg", "audio/wav"})
    public Response speak(
            TranslationRequest request,
            @QueryParam("provider") String provider) {

        if (request == null || request.getText() == null
                || request.getText().isBlank()) {

            return Response.status(Response.Status.BAD_REQUEST)
                    .entity("Text must not be empty")
                    .build();
        }

        try {
            TtsService.GeneratedAudio audio =
                    ttsService.generateAudio(request.getText(), provider);

            return Response.ok(audio.content())
                    .header("Content-Type", audio.contentType())
                    .header("Content-Disposition", "attachment; filename=\""
                            + audio.fileName() + "\"")
                    .build();

        } catch (IllegalArgumentException e) {
            return Response.status(Response.Status.BAD_REQUEST)
                    .entity(e.getMessage())
                    .build();
        } catch (Exception e) {
            e.printStackTrace();
            return Response.serverError()
                    .entity("Audio generation failed")
                    .build();
        }
    }

}
