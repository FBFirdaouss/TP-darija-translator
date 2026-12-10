package ma.translator.dto;

/**
 * Data-transfer object intended to carry text and a speech provider choice.
 * It is currently unused by the Java API; the {@code /speak} endpoint accepts
 * {@code TranslationRequest} instead.
 */
public class SpeechRequest {
    private String text;
    private String provider = "microsoft-mouna";

    public SpeechRequest() {
    }

    public String getText() {
        return text;
    }

    public void setText(String text) {
        this.text = text;
    }

    public String getProvider() {
        return provider;
    }

    public void setProvider(String provider) {
        this.provider = provider;
    }
}