
const API_URL = "http://localhost:8080/api/translator/translate";
const SPEAK_API_URL = "http://localhost:8080/api/translator/speak";

const username = "admin";
const password = "admin123";

const inputText = document.getElementById("inputText");
const translateBtn = document.getElementById("translateBtn");
const result = document.getElementById("result");

const listenBtn = document.getElementById("listenBtn");
const stopBtn = document.getElementById("stopBtn");

const AUTH_HEADER =
    "Basic " + btoa(username + ":" + password);

let audioPlayer = null;
let currentAudioUrl = null;

// État initial des boutons
listenBtn.disabled = true;
stopBtn.disabled = true;

// Récupérer automatiquement le texte sélectionné
// Load the selected text saved by background.js and prefill the translator input.
document.addEventListener("DOMContentLoaded", async () => {
    const data = await chrome.storage.local.get("selectedText");

    if (data.selectedText) {
        inputText.value = data.selectedText;
    }
});

// Traduire le texte
// Send the entered text to the translation API when the user clicks Translate.
translateBtn.addEventListener("click", async () => {
    const text = inputText.value.trim();

    if (!text) {
        result.textContent = "Veuillez saisir un texte.";
        listenBtn.disabled = true;
        return;
    }

    result.textContent = "Traduction en cours...";
    translateBtn.disabled = true;
    listenBtn.disabled = true;

    stopAudio();
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 70_000);

    try {
        // Call the protected translation endpoint and send the text as JSON.
        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": AUTH_HEADER
            },
            body: JSON.stringify({ text: text }),
            signal: controller.signal
        });

        const responseBody = await response.text();
        let data = {};
        if (responseBody) {
            try {
                data = JSON.parse(responseBody);
            } catch {
                data = { message: responseBody };
            }
        }

        if (!response.ok) {
            throw new Error(
                data.message || data.error || "Erreur HTTP : " + response.status
            );
        }

        if (typeof data.translatedText !== "string" || !data.translatedText.trim()) {
            throw new Error("La réponse du serveur ne contient aucune traduction.");
        }

        result.textContent = data.translatedText;

        // Activer le bouton audio après une traduction réussie
        listenBtn.disabled = !data.translatedText;

    } catch (error) {
        const message = error.name === "AbortError"
            ? "Délai dépassé : le serveur Gemini n'a pas répondu à temps."
            : error.message;
        result.textContent = "Erreur : " + message;
        listenBtn.disabled = true;
        console.error("Erreur traduction :", error);

    } finally {
        clearTimeout(timeoutId);
        translateBtn.disabled = false;
    }
});

// Arrêter et nettoyer la lecture précédente
function stopAudio() {
    if (audioPlayer) {
        audioPlayer.pause();
        audioPlayer.currentTime = 0;
        audioPlayer = null;
    }

    if (currentAudioUrl) {
        URL.revokeObjectURL(currentAudioUrl);
        currentAudioUrl = null;
    }

    listenBtn.disabled = !result.textContent.trim();
    listenBtn.textContent = "🔊 Écouter la traduction";
    stopBtn.disabled = true;
}

// Lire la traduction avec Edge-TTS
listenBtn.addEventListener("click", async () => {
    const translation = result.textContent.trim();

    console.log("BOUTON AUDIO CLIQUÉ");

    if (!translation || translation === "Traduction en cours...") {
        alert("Aucune traduction à écouter.");
        return;
    }

    try {
        listenBtn.disabled = true;
        listenBtn.textContent = "⏳ Génération audio...";

        stopAudio();

        // Réactiver l'état de chargement
        listenBtn.disabled = true;
        listenBtn.textContent = "⏳ Génération audio...";

        const response = await fetch(SPEAK_API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": AUTH_HEADER
            },
            body: JSON.stringify({ text: translation })
        });

        if (!response.ok) {
            throw new Error(
                "Erreur HTTP : " + response.status
            );
        }

        const audioBlob = await response.blob();

        if (audioBlob.size === 0) {
            throw new Error("Le fichier audio est vide.");
        }

        currentAudioUrl = URL.createObjectURL(audioBlob);
        audioPlayer = new Audio(currentAudioUrl);

        audioPlayer.onended = () => {
            stopAudio();
        };

        audioPlayer.onerror = () => {
            stopAudio();
            alert("Impossible de lire le fichier audio.");
        };

        await audioPlayer.play();

        stopBtn.disabled = false;
        listenBtn.textContent = "🔊 Lecture en cours";

    } catch (error) {
        console.error("Erreur audio :", error);

        stopAudio();

        alert(
            "Impossible de générer ou lire la traduction audio : " +
            error.message
        );
    }
});

// Arrêter la lecture
stopBtn.addEventListener("click", () => {
    stopAudio();
});
