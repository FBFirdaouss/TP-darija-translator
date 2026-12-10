const sourceText = document.querySelector('#source-text');
const translation = document.querySelector('#translation');
const translateButton = document.querySelector('#translate-button');
const clearButton = document.querySelector('#clear-button');
const copyButton = document.querySelector('#copy-button');
const speakButton = document.querySelector('#speak-button');
const stopButton = document.querySelector('#stop-button');
const providerSelect = document.querySelector('#provider');
const statusMessage = document.querySelector('#status');

let translatedText = '';
let currentAudio = null;
let currentAudioUrl = null;
let isBusy = false;

function setStatus(message, isError = false) {
    statusMessage.textContent = message;
    statusMessage.classList.toggle('is-error', isError);
}

function updateControls() {
    translateButton.disabled = isBusy;
    clearButton.disabled = isBusy;
    providerSelect.disabled = isBusy;
    speakButton.disabled = isBusy || !translatedText;
    copyButton.disabled = !translatedText;
    stopButton.disabled = !currentAudio;
}

function setTranslation(text) {
    translatedText = text;
    translation.textContent = text || 'Votre traduction apparaîtra ici.';
    translation.classList.toggle('is-placeholder', !text);
    updateControls();
}

async function postJson(url, payload) {
    const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
    });
    if (!response.ok) {
        let message = `La requête a échoué (HTTP ${response.status}).`;
        try {
            const error = await response.json();
            message = error.error || message;
        } catch {
            // Garder le message HTTP si la réponse n’est pas du JSON.
        }
        throw new Error(message);
    }
    return response;
}

async function translate() {
    const text = sourceText.value.trim();
    if (!text) {
        setStatus('Saisissez un texte en anglais avant de traduire.', true);
        sourceText.focus();
        return;
    }

    stopAudio();
    setTranslation('');
    isBusy = true;
    updateControls();
    setStatus('Traduction en cours…');
    try {
        const response = await postJson('/api/translate', { text });
        const result = await response.json();
        if (typeof result.translatedText !== 'string' || !result.translatedText.trim()) {
            throw new Error('La réponse ne contient pas de traduction.');
        }
        setTranslation(result.translatedText);
        setStatus('Traduction terminée.');
    } catch (error) {
        setStatus(error.message || 'Impossible de contacter l’API Python.', true);
    } finally {
        isBusy = false;
        updateControls();
    }
}

function stopAudio() {
    if (currentAudio) {
        currentAudio.pause();
        currentAudio.currentTime = 0;
        currentAudio = null;
    }
    if (currentAudioUrl) {
        URL.revokeObjectURL(currentAudioUrl);
        currentAudioUrl = null;
    }
    updateControls();
}

async function speak() {
    if (!translatedText) return;

    stopAudio();
    isBusy = true;
    updateControls();
    setStatus('Génération de la voix en cours…');
    try {
        const response = await postJson('/api/speak', {
            text: translatedText,
            provider: providerSelect.value || null,
        });
        currentAudioUrl = URL.createObjectURL(await response.blob());
        currentAudio = new Audio(currentAudioUrl);
        currentAudio.addEventListener('ended', stopAudio, { once: true });
        currentAudio.addEventListener('error', () => {
            stopAudio();
            setStatus('Impossible de lire le fichier audio.', true);
        }, { once: true });
        await currentAudio.play();
        setStatus('Lecture audio en cours.');
    } catch (error) {
        stopAudio();
        setStatus(error.message || 'Impossible de générer ou lire la voix.', true);
    } finally {
        isBusy = false;
        updateControls();
    }
}

translateButton.addEventListener('click', translate);
speakButton.addEventListener('click', speak);
stopButton.addEventListener('click', () => {
    stopAudio();
    setStatus('Lecture arrêtée.');
});
copyButton.addEventListener('click', async () => {
    if (!translatedText) return;
    try {
        if (navigator.clipboard?.writeText) {
            await navigator.clipboard.writeText(translatedText);
        } else {
            const temporaryInput = document.createElement('textarea');
            temporaryInput.value = translatedText;
            temporaryInput.style.position = 'fixed';
            temporaryInput.style.opacity = '0';
            document.body.append(temporaryInput);
            temporaryInput.select();
            const copied = document.execCommand('copy');
            temporaryInput.remove();
            if (!copied) throw new Error('La copie n’est pas disponible dans ce navigateur.');
        }
        setStatus('Traduction copiée dans le presse-papiers.');
    } catch {
        setStatus('La copie dans le presse-papiers a échoué.', true);
    }
});
clearButton.addEventListener('click', () => {
    stopAudio();
    sourceText.value = '';
    setTranslation('');
    setStatus('');
    sourceText.focus();
});

updateControls();