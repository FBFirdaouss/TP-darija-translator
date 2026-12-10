<?php

$apiUrl = 'http://localhost:8080/api/translator/translate';
$speakApiUrl = 'http://localhost:8080/api/translator/speak';
$username = 'admin';
$password = 'admin123';

$text = '';
$originalText = null;
$translatedText = null;
$errorMessage = null;
$saveMessage = null;

if (($_GET['action'] ?? '') === 'speak') {
    header('Cache-Control: no-store');

    if (($_SERVER['REQUEST_METHOD'] ?? 'GET') !== 'POST') {
        http_response_code(405);
        header('Allow: POST');
        header('Content-Type: text/plain; charset=UTF-8');
        echo 'Use POST to request speech audio.';
        exit;
    }

    if (!function_exists('curl_init')) {
        http_response_code(503);
        header('Content-Type: text/plain; charset=UTF-8');
        echo 'The PHP cURL extension is not enabled.';
        exit;
    }

    $speechRequest = json_decode((string) file_get_contents('php://input'), true);
    $speechText = is_array($speechRequest) && isset($speechRequest['text']) && is_string($speechRequest['text'])
        ? trim($speechRequest['text'])
        : '';

    if ($speechText === '') {
        http_response_code(400);
        header('Content-Type: text/plain; charset=UTF-8');
        echo 'Text must not be empty.';
        exit;
    }

    $speechBody = json_encode(['text' => $speechText], JSON_UNESCAPED_UNICODE);
    if ($speechBody === false) {
        http_response_code(400);
        header('Content-Type: text/plain; charset=UTF-8');
        echo 'The text could not be encoded as a speech request.';
        exit;
    }

    $ch = curl_init($speakApiUrl);
    curl_setopt_array($ch, [
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => $speechBody,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_HTTPHEADER => ['Content-Type: application/json'],
        CURLOPT_USERPWD => "$username:$password",
        CURLOPT_CONNECTTIMEOUT => 10,
        CURLOPT_TIMEOUT => 180,
    ]);

    $audioResponse = curl_exec($ch);
    $statusCode = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $contentType = (string) curl_getinfo($ch, CURLINFO_CONTENT_TYPE);
    $curlError = curl_error($ch);
    curl_close($ch);

    if ($audioResponse === false) {
        http_response_code(502);
        header('Content-Type: text/plain; charset=UTF-8');
        echo 'Could not contact the speech API.';
        if ($curlError !== '') {
            echo ' ' . $curlError;
        }
        exit;
    }

    $mimeType = strtolower(trim(explode(';', $contentType)[0]));
    if ($statusCode < 200 || $statusCode >= 300) {
        http_response_code($statusCode >= 400 && $statusCode <= 599 ? $statusCode : 502);
        header('Content-Type: text/plain; charset=UTF-8');
        echo trim($audioResponse) !== '' ? $audioResponse : 'Speech generation failed.';
        exit;
    }

    if (!in_array($mimeType, ['audio/mpeg', 'audio/wav'], true)) {
        http_response_code(502);
        header('Content-Type: text/plain; charset=UTF-8');
        echo 'The speech API returned an unsupported audio format.';
        exit;
    }

    header('Content-Type: ' . $mimeType);
    header('Content-Disposition: inline; filename="darija.' . ($mimeType === 'audio/wav' ? 'wav' : 'mp3') . '"');
    header('X-Content-Type-Options: nosniff');
    echo $audioResponse;
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? 'GET') === 'POST') {
    $text = trim((string) ($_POST['text'] ?? ''));

    if ($text === '') {
        $errorMessage = 'Please enter some English text to translate.';
    } elseif (!function_exists('curl_init')) {
        $errorMessage = 'The PHP cURL extension is not enabled. Enable it and restart the PHP server.';
    } else {
        $requestBody = json_encode(['text' => $text], JSON_UNESCAPED_UNICODE);

        if ($requestBody === false) {
            $errorMessage = 'The text could not be encoded as a translation request.';
        } else {
            $ch = curl_init($apiUrl);

            curl_setopt_array($ch, [
                CURLOPT_POST => true,
                CURLOPT_POSTFIELDS => $requestBody,
                CURLOPT_RETURNTRANSFER => true,
                CURLOPT_HTTPHEADER => ['Content-Type: application/json'],
                CURLOPT_USERPWD => "$username:$password",
                CURLOPT_CONNECTTIMEOUT => 10,
                CURLOPT_TIMEOUT => 70,
            ]);

            $apiResponse = curl_exec($ch);
            $statusCode = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
            $curlError = curl_error($ch);
            curl_close($ch);

            if ($apiResponse === false) {
                $errorMessage = 'Could not contact the translation API. Make sure Spring Boot is running on port 8080.';
                if ($curlError !== '') {
                    $errorMessage .= ' Details: ' . $curlError;
                }
            } else {
                $apiResult = json_decode($apiResponse, true);

                if ($statusCode < 200 || $statusCode >= 300) {
                    $errorMessage = "The translation API returned HTTP $statusCode.";
                    $apiError = is_array($apiResult)
                        ? ($apiResult['message'] ?? $apiResult['error'] ?? null)
                        : trim($apiResponse);
                    if (is_string($apiError) && $apiError !== '') {
                        $errorMessage .= ' ' . $apiError;
                    }
                } elseif (!is_array($apiResult) || !isset($apiResult['translatedText']) || !is_string($apiResult['translatedText'])) {
                    $errorMessage = 'The translation API returned an unexpected response.';
                } else {
                    $originalText = isset($apiResult['originalText']) && is_string($apiResult['originalText'])
                        ? $apiResult['originalText']
                        : $text;
                    $translatedText = $apiResult['translatedText'];

                    $safeOriginalText = htmlspecialchars($originalText, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
                    $safeTranslatedText = htmlspecialchars($translatedText, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
                    $exportHtml = <<<HTML
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Darija translation</title>
</head>
<body>
    <h1>Original text</h1>
    <p dir="ltr">$safeOriginalText</p>
    <h1>Moroccan Darija translation</h1>
    <p dir="rtl" lang="ar">$safeTranslatedText</p>
</body>
</html>
HTML;

                    if (file_put_contents(__DIR__ . '/translation.html', $exportHtml) !== false) {
                        $saveMessage = 'A copy of this translation was saved to translation.html.';
                    }
                }
            }
        }
    }
}

$safeText = htmlspecialchars($text, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
$safeOriginalText = $originalText === null
    ? ''
    : htmlspecialchars($originalText, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
$safeTranslatedText = $translatedText === null
    ? ''
    : htmlspecialchars($translatedText, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
$safeErrorMessage = $errorMessage === null
    ? ''
    : htmlspecialchars($errorMessage, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
$safeSaveMessage = $saveMessage === null
    ? ''
    : htmlspecialchars($saveMessage, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Darija Translator</title>
    <style>
        :root {
            color-scheme: light;
            font-family: Inter, "Segoe UI", Arial, sans-serif;
            color: #26332e;
            background: #f4f6f2;
        }

        * { box-sizing: border-box; }

        body {
            min-height: 100vh;
            margin: 0;
            padding: 48px 20px;
            background: radial-gradient(circle at top left, #e5eee7, transparent 38%), #f4f6f2;
        }

        main {
            width: min(100%, 760px);
            margin: 0 auto;
        }

        .header { margin-bottom: 26px; text-align: center; }
        .logo {
            display: inline-flex;
            align-items: center;
            gap: 10px;
            padding: 8px 13px;
            border: 1px solid #d5e3d8;
            border-radius: 999px;
            background: #fff;
            color: #236449;
            font-size: 13px;
            font-weight: 700;
            letter-spacing: 0.04em;
        }
        .logo span[lang="ar"] { letter-spacing: 0; }
        .logo .brand-arrow { color: #8a9a8f; font-size: 16px; }
        h1 { margin: 13px 0 8px; color: #243b31; font-size: clamp(26px, 5vw, 36px); }
        .subtitle { margin: 0; color: #68766d; }

        .card {
            margin-top: 20px;
            padding: clamp(20px, 5vw, 30px);
            border: 1px solid #e1e8e1;
            border-radius: 20px;
            background: #fff;
            box-shadow: 0 12px 34px rgb(38 64 48 / 7%);
        }

        label, h2 { display: block; margin: 0 0 14px; color: #315d46; font-size: 17px; font-weight: 700; }

        textarea {
            display: block;
            width: 100%;
            min-height: 170px;
            resize: vertical;
            padding: 15px;
            border: 1px solid #d9e2da;
            border-radius: 12px;
            background: #fbfcfa;
            color: #26332e;
            font: inherit;
            line-height: 1.6;
        }

        textarea:focus { outline: 3px solid #e0ece3; border-color: #4b8061; }

        button {
            width: 100%;
            margin-top: 16px;
            padding: 14px 18px;
            border: 0;
            border-radius: 12px;
            background: #28664b;
            color: #fff;
            cursor: pointer;
            font: inherit;
            font-weight: 700;
        }

        button:hover { background: #1f543c; }
        button:focus-visible { outline: 3px solid #b9d1c0; outline-offset: 3px; }

        .message { margin: 18px 0 0; padding: 13px 15px; border-radius: 10px; line-height: 1.5; }
        .error { border: 1px solid #f0c9ce; background: #fff3f4; color: #9c3442; }
        .success { border: 1px solid #d6ebdd; background: #f1fbf4; color: #326c43; }

        .result { margin-top: 22px; padding-top: 20px; border-top: 1px solid #e6ebe5; }
        .result:first-of-type { margin-top: 0; padding-top: 0; border-top: 0; }
        .result p { margin: 0; line-height: 1.8; overflow-wrap: anywhere; }
        .original { direction: ltr; text-align: left; white-space: pre-wrap; }
        .translated { direction: rtl; text-align: right; font-size: 22px; white-space: pre-wrap; }
        .audio-player { display: block; width: 100%; margin-top: 14px; }
        .audio-status { min-height: 1.5em; margin: 10px 0 0; color: #68766d; font-size: 14px; }

        @media (max-width: 520px) {
            body { padding: 28px 14px; }
            .card { border-radius: 16px; }
        }
    </style>
</head>
<body>
<main>
    <header class="header">
        <div class="logo" aria-label="English to Moroccan Darija">
            <span>EN</span><span class="brand-arrow" aria-hidden="true">→</span><span lang="ar">الدارجة</span>
        </div>
        <h1>Darija Translator</h1>
        <p class="subtitle">Translate English into Moroccan Darija</p>
    </header>

    <section class="card" aria-labelledby="input-heading">
        <form method="post">
            <label id="input-heading" for="text">Enter your text in English</label>
            <textarea id="text" name="text" placeholder="Write something in English..." required><?= $safeText ?></textarea>
            <button type="submit">Translate</button>
        </form>

        <?php if ($safeErrorMessage !== ''): ?>
            <p class="message error" role="alert"><?= $safeErrorMessage ?></p>
        <?php endif; ?>
    </section>

    <?php if ($translatedText !== null): ?>
        <section class="card" aria-label="Translation result" aria-live="polite">
            <div class="result">
                <h2>Original text</h2>
                <p class="original"><?= $safeOriginalText ?></p>
            </div>
            <div class="result">
                <h2>Moroccan Darija translation</h2>
                <p id="translated-text" class="translated" lang="ar"><?= $safeTranslatedText ?></p>
                <button id="speak-button" type="button">🔊 Listen to translation</button>
                <audio id="speech-audio" class="audio-player" controls hidden></audio>
                <p id="speech-status" class="audio-status" role="status" aria-live="polite"></p>
            </div>
            <?php if ($safeSaveMessage !== ''): ?>
                <p class="message success"><?= $safeSaveMessage ?></p>
            <?php endif; ?>
        </section>
    <?php endif; ?>
</main>
<script>
(() => {
    const speakButton = document.getElementById('speak-button');
    const translatedText = document.getElementById('translated-text');
    const audioPlayer = document.getElementById('speech-audio');
    const status = document.getElementById('speech-status');

    if (!speakButton || !translatedText || !audioPlayer || !status) return;

    let audioUrl = null;

    speakButton.addEventListener('click', async () => {
        if (audioUrl) {
            audioPlayer.currentTime = 0;
            try {
                await audioPlayer.play();
                status.textContent = 'Playing the Darija translation.';
            } catch {
                status.textContent = 'Audio is ready. Use the player controls to listen.';
            }
            return;
        }

        const text = translatedText.textContent.trim();
        if (!text) return;

        speakButton.disabled = true;
        speakButton.textContent = 'Generating audio...';
        status.textContent = 'Generating speech audio. Please wait.';

        try {
            const response = await fetch(`${window.location.pathname}?action=speak`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text }),
            });

            if (!response.ok) {
                const details = (await response.text()).trim();
                throw new Error(details || `Speech generation failed (HTTP ${response.status}).`);
            }

            const audioBlob = await response.blob();
            if (!audioBlob.type.startsWith('audio/')) {
                throw new Error('The speech API returned an unsupported audio format.');
            }

            audioUrl = URL.createObjectURL(audioBlob);
            audioPlayer.src = audioUrl;
            audioPlayer.hidden = false;
            audioPlayer.load();

            try {
                await audioPlayer.play();
                status.textContent = 'Playing the Darija translation.';
            } catch {
                status.textContent = 'Audio is ready. Use the player controls to listen.';
            }
        } catch (error) {
            status.textContent = error instanceof Error ? error.message : 'Could not generate speech audio.';
        } finally {
            speakButton.disabled = false;
            speakButton.textContent = '🔊 Listen to translation';
        }
    });

    audioPlayer.addEventListener('ended', () => {
        status.textContent = 'Playback finished.';
    });

    window.addEventListener('beforeunload', () => {
        if (audioUrl) URL.revokeObjectURL(audioUrl);
    });
})();
</script>
</body>
</html>
