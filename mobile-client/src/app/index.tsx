
import React, { useRef, useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
  Alert,
  ActivityIndicator,
} from 'react-native';

import { SafeAreaView } from 'react-native-safe-area-context';
import * as Clipboard from 'expo-clipboard';
import Constants from 'expo-constants';
import { createAudioPlayer, setAudioModeAsync, type AudioPlayer } from 'expo-audio';
import * as FileSystem from 'expo-file-system/legacy';
import { encode } from 'base64-arraybuffer';
// Use localhost on web and the Expo development server's LAN address on a phone.
// Build the translation and text-to-speech endpoint URLs.
// Development-only HTTP Basic credentials; do not put production credentials in a client app.
// URLs du backend Spring Boot
const metroHost = Constants.expoConfig?.hostUri?.replace(/^[a-z]+:\/\//i, '').split(':')[0];
const API_BASE_URL = process.env.EXPO_PUBLIC_API_BASE_URL ??
    (Platform.OS === 'web'
        ? 'http://localhost:8080/api/translator'
        : `http://${metroHost ?? '192.168.1.5'}:8080/api/translator`);

const API_URL = `${API_BASE_URL}/translate`;
const SPEAK_API_URL = `${API_BASE_URL}/speak`;

const readBlobAsBase64 = (blob: Blob): Promise<string> =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result !== 'string') {
        reject(new Error('Impossible de convertir le fichier audio.'));
        return;
      }

      const separatorIndex = reader.result.indexOf(',');
      if (separatorIndex === -1) {
        reject(new Error('Impossible de convertir le fichier audio.'));
        return;
      }

      resolve(reader.result.slice(separatorIndex + 1));
    };
    reader.onerror = () =>
      reject(reader.error ?? new Error('Impossible de lire le fichier audio.'));
    reader.readAsDataURL(blob);
  });

// Authentification Basic
const AUTH_HEADER = 'Basic ' + btoa('admin:admin123');

export default function HomeScreen() {
  const [inputText, setInputText] = useState('');
  const [translatedText, setTranslatedText] = useState('');

  const [isTranslating, setIsTranslating] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);

  const soundRef = useRef<AudioPlayer | null>(null);
  const soundStatusSubscriptionRef = useRef<{ remove: () => void } | null>(null);
  const webAudioRef = useRef<HTMLAudioElement | null>(null);

  // Traduction anglais vers darija
  const handleTranslate = async () => {
    if (!inputText.trim()) {
      Alert.alert('Attention', 'Veuillez saisir un texte en anglais.');
      return;
    }

    try {
      setIsTranslating(true);
      setTranslatedText('');

      const response = await fetch(API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: AUTH_HEADER,
        },
        body: JSON.stringify({
          text: inputText,
        }),
      });

      if (!response.ok) {
        throw new Error('Erreur lors de la traduction.');
      }

      const data = await response.json();

      setTranslatedText(data.translatedText);
    } catch (error) {
      console.error(error);
      Alert.alert(
          'Erreur',
          'Impossible de contacter le serveur. Vérifiez que Spring Boot est démarré.'
      );
    } finally {
      setIsTranslating(false);
    }
  };

  // Copier la traduction
  const handleCopy = async () => {
    if (!translatedText) return;

    await Clipboard.setStringAsync(translatedText);

    Alert.alert('Succès', 'Traduction copiée !');
  };

  // Arrêter et libérer le son précédent
  const releasePreviousAudio = async () => {
    if (webAudioRef.current) {
      webAudioRef.current.pause();
      webAudioRef.current.currentTime = 0;
      webAudioRef.current = null;
    }

    if (soundStatusSubscriptionRef.current) {
      soundStatusSubscriptionRef.current.remove();
      soundStatusSubscriptionRef.current = null;
    }

    if (soundRef.current) {
      soundRef.current.pause();
      soundRef.current.remove();
      soundRef.current = null;
    }
    setIsSpeaking(false);
  };

  const playAudioBase64 = async (audioBase64: string, contentType: string) => {
    if (Platform.OS === 'web') {
      const audio = new window.Audio(`data:${contentType};base64,${audioBase64}`);
      webAudioRef.current = audio;

      audio.onended = () => {
        webAudioRef.current = null;
        setIsSpeaking(false);
      };
      audio.onerror = () => {
        webAudioRef.current = null;
        setIsSpeaking(false);
        Alert.alert('Erreur', 'Impossible de lire le fichier audio.');
      };

      await audio.play();
      setIsSpeaking(true);
      return;
    }

    const audioExtension = contentType.includes('wav') ? 'wav' : 'mp3';
    const audioUri =
        FileSystem.cacheDirectory + `darija-${Date.now()}.${audioExtension}`;

    await FileSystem.writeAsStringAsync(audioUri, audioBase64, {
      encoding: FileSystem.EncodingType.Base64,
    });
    await setAudioModeAsync({
      allowsRecording: false,
      playsInSilentMode: true,
    });
    const player = createAudioPlayer(audioUri);
    soundRef.current = player;
    soundStatusSubscriptionRef.current = player.addListener(
        'playbackStatusUpdate',
        (status) => {
          if (!status.didJustFinish) return;
          soundStatusSubscriptionRef.current?.remove();
          soundStatusSubscriptionRef.current = null;
          if (soundRef.current === player) {
            soundRef.current = null;
            setIsSpeaking(false);
          }
          player.remove();
        }
    );
    player.play();
  };

  // Écouter la traduction avec le fournisseur TTS configuré
  const handleSpeak = async (textToSpeak = translatedText) => {
    if (!textToSpeak.trim()) {
      Alert.alert('Attention', 'Aucune traduction à écouter.');
      return;
    }

    try {
      await releasePreviousAudio();
      setIsSpeaking(true);

      const response = await fetch(SPEAK_API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: AUTH_HEADER,
        },
        body: JSON.stringify({ text: textToSpeak }),
      });

      if (!response.ok) {
        throw new Error('Impossible de générer le fichier audio.');
      }

      const audioContentType =
          response.headers.get('content-type') ?? 'audio/mpeg';
      const audioBlob = await response.blob();
      const audioBase64 = Platform.OS === 'web'
          ? encode(await audioBlob.arrayBuffer())
          : await readBlobAsBase64(audioBlob);
      await playAudioBase64(
          audioBase64,
          audioContentType
      );

    } catch (error) {
      console.error('Erreur audio :', error);
      setIsSpeaking(false);

      Alert.alert(
          'Erreur audio',
          'Impossible de lire la traduction. Vérifiez le serveur.'
      );
    }
  };

  // Arrêter la lecture
  const handleStop = async () => {
    await releasePreviousAudio();
  };

  // Effacer les textes et arrêter le son
  const handleClear = async () => {
    await releasePreviousAudio();

    setInputText('');
    setTranslatedText('');
  };

  return (
      <SafeAreaView style={styles.safeArea}>
        <KeyboardAvoidingView
            style={styles.container}
            behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        >
          <ScrollView
              contentContainerStyle={styles.scrollContent}
              keyboardShouldPersistTaps="handled"
          >
            {/* En-tête */}
            <View style={styles.header}>
              <View style={styles.brandMark}>
                <Text style={styles.logo}>د</Text>
              </View>
              <View style={styles.brandCopy}>
                <Text style={styles.eyebrow}>DARIJA · MAROC</Text>
                <Text style={styles.title}>Darija Translator</Text>
                <Text style={styles.subtitle}>English to Moroccan Darija</Text>
              </View>
            </View>

            {/* Zone de saisie */}
            <View style={styles.card}>
              <Text style={styles.sectionTitle}>
                Enter your text in English
              </Text>

              <TextInput
                  style={styles.textInput}
                  placeholder="Write something in English..."
                  placeholderTextColor="#999"
                  multiline
                  value={inputText}
                  onChangeText={setInputText}
                  textAlignVertical="top"
              />

              <TouchableOpacity
                  style={styles.translateButton}
                  onPress={handleTranslate}
                  disabled={isTranslating}
              >
                {isTranslating ? (
                    <ActivityIndicator color="#FFFFFF" />
                ) : (
                    <Text style={styles.buttonText}>
                      Translate
                    </Text>
                )}
              </TouchableOpacity>
            </View>

            {/* Résultat */}
            {translatedText !== '' && (
                <View style={styles.resultCard}>
                  <Text style={styles.sectionTitle}>
                    Moroccan Darija Translation
                  </Text>

                  <Text style={styles.translationText}>
                    {translatedText}
                  </Text>

                  {/* Copier */}
                  <TouchableOpacity
                      style={styles.secondaryButton}
                      onPress={handleCopy}
                  >
                    <Text style={styles.secondaryButtonText}>
                      📋 Copy translation
                    </Text>
                  </TouchableOpacity>

                  {/* Écouter */}
                  <TouchableOpacity
                      style={styles.listenButton}
                      onPress={() => { void handleSpeak(); }}
                      disabled={isSpeaking}
                  >
                    {isSpeaking ? (
                        <ActivityIndicator color="#FFFFFF" />
                    ) : (
                        <Text style={styles.buttonText}>
                          🔊 Listen to translation
                        </Text>
                    )}
                  </TouchableOpacity>

                  {/* Arrêter */}
                  {isSpeaking && (
                      <TouchableOpacity
                          style={styles.stopButton}
                          onPress={handleStop}
                      >
                        <Text style={styles.stopButtonText}>
                          ⏹ Stop playback
                        </Text>
                      </TouchableOpacity>
                  )}
                </View>
            )}

            {/* Effacer */}
            <TouchableOpacity
                style={styles.clearButton}
                onPress={handleClear}
            >
              <Text style={styles.clearButtonText}>
                Clear
              </Text>
            </TouchableOpacity>

            {/* Pied de page */}
            <Text style={styles.footer}>
              Made with ❤️ for Moroccan Darija
            </Text>
          </ScrollView>
        </KeyboardAvoidingView>
      </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#f3f7f6',
  },

  container: {
    flex: 1,
  },

  scrollContent: {
    flexGrow: 1,
    padding: 18,
    paddingBottom: 32,
  },

  header: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 12,
    marginBottom: 24,
    gap: 14,
  },

  brandMark: {
    width: 52,
    height: 52,
    flex: 0,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 16,
    backgroundColor: '#147461',
  },

  brandCopy: {
    flex: 1,
  },

  logo: {
    color: '#ffffff',
    fontSize: 27,
    fontWeight: '700',
  },

  eyebrow: {
    marginBottom: 3,
    color: '#147461',
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 1.3,
  },

  title: {
    color: '#172b2a',
    fontSize: 23,
    fontWeight: '700',
    letterSpacing: -0.5,
  },

  subtitle: {
    marginTop: 3,
    color: '#687b79',
    fontSize: 13,
  },

  card: {
    backgroundColor: '#ffffff',
    borderColor: '#dce7e4',
    borderWidth: 1,
    borderRadius: 16,
    padding: 20,
    marginBottom: 16,
    shadowColor: '#183a32',
    shadowOffset: { width: 0, height: 5 },
    shadowOpacity: 0.04,
    shadowRadius: 12,
    elevation: 2,
  },

  sectionTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: '#147461',
    marginBottom: 12,
  },

  textInput: {
    minHeight: 130,
    borderWidth: 1,
    borderColor: '#dce7e4',
    borderRadius: 11,
    padding: 14,
    fontSize: 15,
    color: '#172b2a',
    backgroundColor: '#fbfdfc',
  },

  translateButton: {
    backgroundColor: '#147461',
    padding: 14,
    borderRadius: 10,
    alignItems: 'center',
    marginTop: 14,
  },

  buttonText: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '700',
  },

  resultCard: {
    backgroundColor: '#ffffff',
    borderColor: '#dce7e4',
    borderWidth: 1,
    borderRadius: 16,
    padding: 20,
    marginBottom: 16,
    shadowColor: '#183a32',
    shadowOffset: { width: 0, height: 5 },
    shadowOpacity: 0.04,
    shadowRadius: 12,
    elevation: 2,
  },

  translationText: {
    fontSize: 20,
    color: '#172b2a',
    lineHeight: 35,
    textAlign: 'right',
    writingDirection: 'rtl',
    marginBottom: 16,
  },

  secondaryButton: {
    backgroundColor: '#e5f1ed',
    padding: 13,
    borderRadius: 10,
    alignItems: 'center',
    marginBottom: 12,
  },

  secondaryButtonText: {
    color: '#147461',
    fontSize: 14,
    fontWeight: '700',
  },

  listenButton: {
    backgroundColor: '#147461',
    padding: 14,
    borderRadius: 10,
    alignItems: 'center',
    marginBottom: 12,
  },

  stopButton: {
    backgroundColor: '#fffafa',
    borderColor: '#f0dedd',
    borderWidth: 1,
    padding: 13,
    borderRadius: 10,
    alignItems: 'center',
  },

  stopButtonText: {
    color: '#9b4540',
    fontSize: 14,
    fontWeight: '700',
  },

  clearButton: {
    borderWidth: 1,
    borderColor: '#dce7e4',
    padding: 13,
    borderRadius: 10,
    alignItems: 'center',
    marginBottom: 25,
  },

  clearButtonText: {
    color: '#172b2a',
    fontSize: 14,
    fontWeight: '700',
  },

  footer: {
    textAlign: 'center',
    color: '#687b79',
    fontSize: 12,
    marginTop: 5,
  },
});
