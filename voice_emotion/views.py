from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.contrib import messages
from .models import VoiceEmotionAnalysis
import os
import json
import traceback
from .debug_logger import log_error
import subprocess
import imageio_ffmpeg
import tempfile

def convert_to_wav(input_path):
    """Converts any audio/video file to a pure WAV file using imageio_ffmpeg"""
    try:
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        ffmpeg_dir = os.path.dirname(ffmpeg_exe)
        
        # Add ffmpeg to PATH so other tools (like audioread) can find it
        if ffmpeg_dir not in os.environ['PATH']:
            os.environ['PATH'] = ffmpeg_dir + os.pathsep + os.environ['PATH']
            
        output_path = input_path + "_converted.wav"
        
        print(f"[INFO] Converting {input_path} to WAV using {ffmpeg_exe}")
        
        # Run ffmpeg to transcode to 22050Hz mono WAV
        cmd = [
            ffmpeg_exe, 
            "-y", 
            "-i", input_path, 
            "-ar", "22050", 
            "-ac", "1", 
            output_path
        ]
        
        # Suppress output unless error
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"[ERROR] FFmpeg error: {result.stderr}")
            return input_path
            
        return output_path
    except Exception as e:
        print(f"[ERROR] FFmpeg conversion failed: {e}")
        return input_path

def analyze_view(request):
    if request.method == 'POST':
        # Handle file upload
        try:
            print("="*50)
            print("VOICE ANALYSIS POST REQUEST")
            print("="*50)
            
            # Check if file was uploaded
            if 'audio_file' not in request.FILES:
                messages.error(request, 'No audio file uploaded')
                return redirect('voice_emotion:analyze')
            
            audio_file = request.FILES['audio_file']
            print(f"[INFO] Received file: {audio_file.name}")
            print(f"[INFO] File size: {audio_file.size} bytes")
            print(f"[INFO] Content type: {audio_file.content_type}")
            
            # Save file
            file_path = default_storage.save(f'voice_uploads/{audio_file.name}', audio_file)
            full_path = default_storage.path(file_path)
            print(f"[INFO] Saved to: {full_path}")
            
            # Convert audio file safely using ffmpeg to avoid librosa NoBackendError
            wav_path = convert_to_wav(full_path)
            
            # Analyze with local model/heuristics
            try:
                from .analyzer import VoiceEmotionAnalyzer
                analyzer = VoiceEmotionAnalyzer()
                result = analyzer.analyze_emotion(wav_path)
                
                # Cleanup temp wav file if created
                if wav_path != full_path and os.path.exists(wav_path):
                    try:
                        os.remove(wav_path)
                    except:
                        pass
                
                print(f"[INFO] Local analysis result: {result}")
                
                if result and result.get('success', False) and 'emotion' in result:
                    emotion = result['emotion']
                    confidence = result.get('confidence', 0.0)
                    if confidence <= 1.0:
                        confidence *= 100
                    
                    all_predictions = result.get('all_predictions', {})
                    all_predictions = {k: v * 100 if v <= 1 else v for k, v in all_predictions.items()}
                else:
                    error_msg = result.get('message', 'Audio was too short or silent. Please speak for at least 3 seconds.') if isinstance(result, dict) else 'Audio could not be analyzed.'
                    messages.error(request, error_msg)
                    return redirect('voice_emotion:analyze')
                    
            except Exception as analyzer_error:
                print(f"[ERROR] Analyzer error: {analyzer_error}")
                traceback.print_exc()
                messages.error(request, f'Analysis failed: {str(analyzer_error)}')
                return redirect('voice_emotion:analyze')
            
            # Save to database
            try:
                user_obj = request.user if request.user.is_authenticated else None
                analysis = VoiceEmotionAnalysis.objects.create(
                    user=user_obj,
                    audio_file=file_path,
                    detected_emotion=emotion,
                    confidence_score=confidence,
                    all_predictions=all_predictions,
                    audio_duration=result.get('duration', 0.0),
                    pitch_mean=result.get('pitch_mean'),
                    pitch_std=result.get('pitch_std'),
                    energy_mean=result.get('energy_mean')
                )
                print(f"[SUCCESS] Saved to database: ID {analysis.id}")
                
                if user_obj:
                    try:
                        from user_dashboard.models import MoodLog
                        MoodLog.objects.create(
                            user=user_obj,
                            emotion=emotion,
                            confidence=confidence,
                            source='voice'
                        )
                    except Exception as ml_err:
                        print(f"[WARNING] Could not save MoodLog: {ml_err}")
            except Exception as db_error:
                print(f"[ERROR] Database error: {db_error}")

            from user_dashboard.captions import get_random_caption, save_caption_history
            from user_dashboard.recommendations import get_recommendations_for_emotion
            caption = get_random_caption(emotion)
            save_caption_history(request.user if request.user.is_authenticated else None, emotion, 'voice', caption)
            recommendations = get_recommendations_for_emotion(emotion)
            tip = get_voice_tip(emotion)

            messages.success(request, f'Audio analyzed! Detected emotion: {emotion.upper()} ({confidence:.1f}%)')
            return render(request, 'voice_emotion/analyze.html', {
                'analyzed': True,
                'emotion': emotion,
                'confidence': round(confidence, 1),
                'all_predictions': {k: round(v, 1) for k, v in all_predictions.items()},
                'caption': caption,
                'tip': tip,
                'recommendations': recommendations
            })
                
        except Exception as e:
            tb = traceback.format_exc()
            print(f"[ERROR] CRITICAL ERROR: {e}")
            log_error(str(e), tb)
            messages.error(request, f'Error: {str(e)}')
            return redirect('voice_emotion:analyze')
    
    # GET request - show the analysis page
    return render(request, 'voice_emotion/analyze.html')


@login_required
def history_view(request):
    """Voice emotion history page"""
    analyses = VoiceEmotionAnalysis.objects.filter(user=request.user).order_by('-analyzed_at')[:50]
    print(f"Loading history: Found {analyses.count()} analyses for user {request.user.username}")
    return render(request, 'voice_emotion/history.html', {'analyses': analyses})


@csrf_exempt
def analyze_emotion_api(request):
    """API endpoint for voice emotion analysis (for AJAX/recorded audio)"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'POST method required'}, status=405)
    
    try:
        print("="*50)
        print("VOICE EMOTION ANALYSIS API CALLED")
        print("="*50)
        
        # Check if file was uploaded
        if 'audio_file' not in request.FILES:
            return JsonResponse({
                'success': False,
                'message': 'No audio file provided'
            }, status=400)
        
        audio_file = request.FILES['audio_file']
        print(f"Received file: {audio_file.name}")
        print(f"File size: {audio_file.size} bytes")
        print(f"Content type: {audio_file.content_type}")
        
        # Save file
        file_path = default_storage.save(f'voice_uploads/{audio_file.name}', audio_file)
        full_path = default_storage.path(file_path)
        print(f"[INFO] Saved to: {full_path}")
        
        # Convert audio file safely using ffmpeg
        wav_path = convert_to_wav(full_path)
        
        # Analyze with local model/heuristics
        try:
            from .analyzer import VoiceEmotionAnalyzer
            analyzer = VoiceEmotionAnalyzer()
            result = analyzer.analyze_emotion(wav_path)
                
            # Cleanup temp wav file if created
            if wav_path != full_path and os.path.exists(wav_path):
                try:
                    os.remove(wav_path)
                except:
                    pass
                
            print(f"[INFO] Local analysis result: {result}")
            
            if result and result.get('success', False) and result.get('emotion'):
                emotion = result['emotion']
                confidence = result.get('confidence', 0.0)
                if confidence <= 1.0:
                    confidence *= 100
                
                all_predictions = result.get('all_predictions', {})
                all_predictions = {k: v * 100 if v <= 1 else v for k, v in all_predictions.items()}
            else:
                error_msg = result.get('message', 'Detection failed. Please speak for at least 2-3 seconds.') if isinstance(result, dict) else 'Audio could not be analyzed.'
                return JsonResponse({
                    'success': False,
                    'message': error_msg
                }, status=422)
                
        except Exception as analyzer_error:
            print(f"[ERROR] Analyzer error: {analyzer_error}")
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'message': f'Analysis failed: {str(analyzer_error)}'
            })
        
        # Save to database
        try:
            user_obj = request.user if request.user.is_authenticated else None
            VoiceEmotionAnalysis.objects.create(
                user=user_obj,
                audio_file=file_path,
                detected_emotion=emotion,
                confidence_score=confidence,
                all_predictions=all_predictions,
                audio_duration=result.get('duration', 0.0),
                pitch_mean=result.get('pitch_mean'),
                pitch_std=result.get('pitch_std'),
                energy_mean=result.get('energy_mean')
            )
            print("[SUCCESS] Saved to database successfully")
            
            if user_obj:
                try:
                    from user_dashboard.models import MoodLog
                    MoodLog.objects.create(
                        user=user_obj,
                        emotion=emotion,
                        confidence=confidence,
                        source='voice'
                    )
                except Exception as ml_err:
                    print(f"[WARNING] Could not save MoodLog: {ml_err}")
        except Exception as db_error:
            print(f"[ERROR] Database save error: {db_error}")
        
        print(f"[INFO] Returning result: {emotion} ({confidence:.1f}%)")
        
        # Get dynamic caption & recommendations
        caption = "Voice emotion analyzed successfully."
        recommendations = {}
        try:
            from user_dashboard.captions import get_random_caption, save_caption_history
            from user_dashboard.recommendations import get_recommendations_for_emotion
            caption = get_random_caption(emotion)
            save_caption_history(request.user if request.user.is_authenticated else None, emotion, 'voice', caption)
            recommendations = get_recommendations_for_emotion(emotion)
        except Exception as cap_err:
            print(f"[WARNING] Caption/Recommendation generation error: {cap_err}")
        
        return JsonResponse({
            'success': True,
            'emotion': emotion,
            'confidence': round(confidence, 2),
            'caption': caption,
            'tip': get_voice_tip(emotion),
            'recommendations': recommendations,
            'all_predictions': {k: round(v, 2) for k, v in all_predictions.items()}
        })
        
    except Exception as e:
        tb = traceback.format_exc()
        print(f"[ERROR] CRITICAL ERROR: {e}")
        log_error(str(e), tb)
        return JsonResponse({
            'success': False,
            'message': f'Server error: {str(e)}'
        }, status=500)

def get_voice_tip(emotion):
    tips = {
        'happy': "Vibrant vocal resonance detected. Great for positive persuasion!",
        'sad': "Low vocal energy. Try a short humming exercise to lift your tone.",
        'angry': "High vocal intensity. Take a deep breath to smooth your resonance.",
        'neutral': "Stable vocal baseline. Perfect for clear, logical communication.",
        'fear': "Vocal tension detected. Relax your jaw and breathe deeply.",
        'calm': "Serene vocal pacing detected. Savor this peaceful, centered state.",
        'disgust': "Sharp vocal inflections. Try softening your tone for better impact.",
        'surprise': "Elevated vocal pitch. Keep this energy for dynamic storytelling!"
    }
    return tips.get(emotion.lower(), "Analyzing acoustic patterns...")
