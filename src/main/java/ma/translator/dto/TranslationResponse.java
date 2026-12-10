package ma.translator.dto;

/**
 * Data-transfer object returned by the translation endpoint, containing
 * both the submitted text and its Darija translation.
 */
public class TranslationResponse {
    private String originalText;
    private String translatedText;

    public TranslationResponse() {
    }

    public TranslationResponse(String originalText, String translatedText) {
        this.originalText = originalText;
        this.translatedText = translatedText;
    }

    public String getOriginalText() {
        return originalText;
    }

    public String getTranslatedText() {
        return translatedText;
    }
}
