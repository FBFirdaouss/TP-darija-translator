package ma.translator.dto;

/**
 * Data-transfer object for JSON requests containing the text to translate
 * or convert to speech.
 */
public class TranslationRequest {
    private String text;

    public TranslationRequest() {
    }

    public TranslationRequest(String text) {
        this.text = text;
    }

    public String getText() {
        return text;
    }

    public void setText(String text) {
        this.text = text;
    }
}
