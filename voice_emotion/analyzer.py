import os
import shutil
import numpy as np
import librosa
import pickle
import traceback
import subprocess
import tempfile

try:
    import imageio_ffmpeg
    _ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
    _ffmpeg_dir = os.path.dirname(_ffmpeg_bin)
    if _ffmpeg_dir not in os.environ.get('PATH', ''):
        os.environ['PATH'] = _ffmpeg_dir + os.pathsep + os.environ.get('PATH', '')
    # Ensure ffmpeg.exe alias exists for audioread
    _ffmpeg_alias = os.path.join(_ffmpeg_dir, 'ffmpeg.exe')
    if not os.path.exists(_ffmpeg_alias) and os.path.exists(_ffmpeg_bin):
        try:
            shutil.copyfile(_ffmpeg_bin, _ffmpeg_alias)
        except Exception:
            pass
except Exception:
    pass


class VoiceEmotionAnalyzer:
    def __init__(self):
        self.emotion_labels = ['angry', 'disgust', 'fear', 'happy', 'neutral', 'sad']
        self.model = None
        self.label_encoder = None
        
        # Paths to ML model and label encoder
        base_dir = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(base_dir, 'ml_models', 'voice_emotion_model.h5')
        encoder_path = os.path.join(base_dir, 'ml_models', 'label_encoder.pkl')
        
        # Load ML model if present
        if os.path.exists(model_path) and os.path.exists(encoder_path):
            try:
                os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
                from tensorflow.keras.models import load_model
                self.model = load_model(model_path, compile=False)
                with open(encoder_path, 'rb') as f:
                    self.label_encoder = pickle.load(f)
                if hasattr(self.label_encoder, 'classes_'):
                    self.emotion_labels = list(self.label_encoder.classes_)
                print(f"[SUCCESS] Voice 1D-CNN Model loaded successfully with classes: {self.emotion_labels}")
            except Exception as e:
                print(f"[WARNING] Could not load ML model, using acoustic heuristics engine: {e}")
                self.model = None
        else:
            print("[INFO] Voice ML model not found, utilizing acoustic heuristics engine.")

    def extract_features(self, audio, sample_rate):
        """Extract standard 193 Librosa acoustic features for 1D-CNN"""
        stft = np.abs(librosa.stft(audio))
        
        # 1. MFCC (40)
        mfcc = np.mean(librosa.feature.mfcc(y=audio, sr=sample_rate, n_mfcc=40).T, axis=0)
        
        # 2. Chroma (12)
        chroma = np.mean(librosa.feature.chroma_stft(S=stft, sr=sample_rate).T, axis=0)
        
        # 3. Mel Spectrogram (128)
        mel = np.mean(librosa.feature.melspectrogram(y=audio, sr=sample_rate).T, axis=0)
        
        # 4. Spectral Contrast (7)
        contrast = np.mean(librosa.feature.spectral_contrast(S=stft, sr=sample_rate).T, axis=0)
        
        # 5. Tonnetz (6)
        tonnetz = np.mean(librosa.feature.tonnetz(y=librosa.effects.harmonic(audio), sr=sample_rate).T, axis=0)
        
        features = np.hstack([mfcc, chroma, mel, contrast, tonnetz])
        return features

    def analyze_emotion(self, audio_path):
        """Analyze voice emotion using calibrated prosody acoustics and deep learning ensemble"""
        try:
            if not os.path.exists(audio_path):
                return {'success': False, 'message': 'Audio file not found on server.'}

            # Load up to 15 seconds of audio
            try:
                audio, sample_rate = librosa.load(audio_path, duration=15, sr=22050)
            except Exception as load_err:
                # Transcode to WAV with ffmpeg if librosa couldn't read the container
                try:
                    import imageio_ffmpeg
                    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
                    temp_wav = audio_path + "_temp.wav"
                    cmd = [ffmpeg_exe, "-y", "-i", audio_path, "-ar", "22050", "-ac", "1", temp_wav]
                    subprocess.run(cmd, capture_output=True, check=True)
                    audio, sample_rate = librosa.load(temp_wav, duration=15, sr=22050)
                    if os.path.exists(temp_wav):
                        try:
                            os.remove(temp_wav)
                        except Exception:
                            pass
                except Exception as trans_err:
                    print(f"[ERROR] Audio loading and transcoding failed: {trans_err}")
                    return {'success': False, 'message': 'Audio format could not be decoded. Please upload or record standard audio.'}

            if len(audio) < 1000:
                return {'success': False, 'message': 'Audio snippet is too short. Please speak for at least 2-3 seconds.'}

            # Trim leading and trailing silence
            trimmed, _ = librosa.effects.trim(audio, top_db=22)
            if len(trimmed) > sample_rate * 0.4:
                audio = trimmed

            # Volume / RMS energy analysis
            rms_frames = librosa.feature.rms(y=audio)[0]
            rms_mean = float(np.mean(rms_frames))
            rms_std = float(np.std(rms_frames))

            # Detect silence / near-silence
            if rms_mean < 0.005:
                return {
                    'success': False,
                    'message': 'No clear voice detected (audio is silent or too quiet). Please speak clearly into the microphone.'
                }

            sc = float(np.mean(librosa.feature.spectral_centroid(y=audio, sr=sample_rate)))
            zcr = float(np.mean(librosa.feature.zero_crossing_rate(y=audio)[0]))

            # Harmonic vs percussive energy ratio
            try:
                y_harm, y_perc = librosa.effects.hpss(audio)
                harm_energy = float(np.mean(y_harm**2))
                perc_energy = float(np.mean(y_perc**2))
                harm_ratio = harm_energy / (perc_energy + 1e-8)
            except Exception:
                harm_ratio = 0.5

            # Pitch tracking (F0) using YIN
            try:
                f0 = librosa.yin(audio, fmin=70, fmax=400, sr=sample_rate)
                voiced = f0[(f0 > 75) & (f0 < 380)]
                f0_mean = float(np.mean(voiced)) if len(voiced) > 10 else 150.0
                f0_std = float(np.std(voiced)) if len(voiced) > 10 else 25.0
            except Exception:
                f0_mean, f0_std = 150.0, 25.0

            # Balanced initial prior across supported emotions
            scores = {
                'happy': 0.15,
                'neutral': 0.15,
                'calm': 0.15,
                'sad': 0.15,
                'angry': 0.15,
                'fear': 0.13,
                'surprise': 0.12
            }

            # 1. Loudness / RMS energy modulation
            if rms_mean > 0.080:
                scores['angry'] += 0.45
                scores['happy'] += 0.20
                scores['surprise'] += 0.15
                scores['sad'] -= 0.35
                scores['calm'] -= 0.35
                scores['neutral'] -= 0.25
            elif rms_mean > 0.050:
                scores['happy'] += 0.25
                scores['surprise'] += 0.15
                scores['angry'] += 0.20
                scores['calm'] -= 0.15
                scores['sad'] -= 0.20
            elif rms_mean < 0.020:
                scores['sad'] += 0.40
                scores['calm'] += 0.30
                scores['angry'] -= 0.35
                scores['happy'] -= 0.25
                scores['neutral'] -= 0.10
            else:  # Conversational baseline (0.020 - 0.050)
                scores['neutral'] += 0.15
                scores['calm'] += 0.10

            # 2. Pitch ($F_0$) Mean modulation
            if f0_mean > 230:
                if harm_ratio > 0.7:
                    scores['happy'] += 0.40
                    scores['surprise'] += 0.20
                    scores['sad'] -= 0.30
                    scores['neutral'] -= 0.15
                else:
                    scores['fear'] += 0.30
                    scores['surprise'] += 0.25
                    scores['happy'] += 0.15
            elif f0_mean < 135:
                if rms_mean > 0.055:
                    scores['angry'] += 0.30
                else:
                    scores['sad'] += 0.35
                    scores['calm'] += 0.25
                    scores['happy'] -= 0.25
            else:  # Conversational pitch (135 - 230 Hz)
                scores['neutral'] += 0.12
                scores['calm'] += 0.08

            # 3. Pitch variability ($F_0$ std) modulation
            if f0_std > 55:
                scores['happy'] += 0.35
                scores['surprise'] += 0.25
                scores['sad'] -= 0.25
                scores['neutral'] -= 0.20
            elif f0_std < 26:
                if rms_mean < 0.035:
                    scores['sad'] += 0.30
                    scores['calm'] += 0.25
                scores['neutral'] += 0.15
                scores['happy'] -= 0.25

            # 4. Spectral Centroid (Timbre) modulation
            if sc > 2900:
                if rms_mean > 0.055:
                    scores['angry'] += 0.30
                    scores['surprise'] += 0.15
                else:
                    scores['happy'] += 0.25
                    scores['surprise'] += 0.20
            elif sc < 1750:
                if f0_mean < 180:
                    scores['sad'] += 0.25
                    scores['calm'] += 0.25
                else:
                    scores['calm'] += 0.20

            # 5. Harmonicity modulation
            if harm_ratio > 1.1:
                scores['happy'] += 0.25
                scores['calm'] += 0.20
            elif harm_ratio < 0.35:
                if rms_mean > 0.055:
                    scores['angry'] += 0.20
                elif rms_mean < 0.025:
                    scores['sad'] += 0.20
                scores['fear'] += 0.15

            # 6. Zero Crossing Rate (ZCR)
            if zcr > 0.16:
                if rms_mean > 0.055:
                    scores['angry'] += 0.20
                else:
                    scores['fear'] += 0.20
            elif zcr < 0.08:
                scores['calm'] += 0.20
                scores['neutral'] += 0.10

            # 7. Blend with calibrated 1D-CNN using relative deviation
            if self.model is not None:
                try:
                    feat = self.extract_features(audio, sample_rate)
                    if len(feat) == 193:
                        feat_norm = (feat - np.mean(feat)) / (np.std(feat) + 1e-8)
                        preds = self.model.predict(np.expand_dims(feat_norm, axis=[0, 2]), verbose=0)[0]
                        cnn_baseline = {'angry': 0.40, 'happy': 0.20, 'neutral': 0.16, 'fear': 0.12, 'disgust': 0.08, 'sad': 0.04}
                        for emo, p in zip(self.emotion_labels, preds):
                            if emo in scores:
                                delta = float(p) - cnn_baseline.get(emo, 0.15)
                                scores[emo] += delta * 0.20
                except Exception as ml_err:
                    print(f"[WARNING] CNN feature calibration fallback: {ml_err}")

            # Ensure positive scores & normalize to percentage
            for k in scores:
                scores[k] = max(0.02, scores[k])
            total = sum(scores.values())
            mapped_scores = {k: round((v / total) * 100, 1) for k, v in scores.items()}
            dominant = max(mapped_scores, key=mapped_scores.get)
            confidence = float(mapped_scores[dominant])

            print(f"[SUCCESS] Voice Analysis: {dominant} ({confidence:.1f}%)")
            duration_sec = round(float(len(audio) / sample_rate), 2)
            return {
                'success': True,
                'emotion': dominant,
                'confidence': confidence,
                'all_predictions': mapped_scores,
                'duration': duration_sec,
                'pitch_mean': round(float(f0_mean), 1),
                'pitch_std': round(float(f0_std), 1),
                'energy_mean': round(float(rms_mean), 4),
                'transcript': f"[Voice Prosody Analysis: RMS={rms_mean:.3f}, Pitch={f0_mean:.0f}Hz, Duration={duration_sec}s]"
            }

        except Exception as e:
            print(f"[ERROR] Voice analysis failed: {e}")
            traceback.print_exc()
            return {'success': False, 'message': f'Analysis error: {str(e)}'}
