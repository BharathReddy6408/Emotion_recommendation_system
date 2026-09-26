import os
import cv2
import numpy as np
import base64
import traceback
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.base import ContentFile
from .models import FacialEmotionAnalysis
from user_dashboard.captions import get_random_caption, save_caption_history
from user_dashboard.recommendations import get_recommendations_for_emotion

# Optional preloading of DeepFace
try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except Exception as e:
    print(f"[WARNING] DeepFace could not be loaded: {e}")
    DEEPFACE_AVAILABLE = False

# Load smile cascade for auxiliary smile verification
SMILE_CASCADE = None
try:
    smile_cascade_path = cv2.data.haarcascades + 'haarcascade_smile.xml'
    if os.path.exists(smile_cascade_path):
        SMILE_CASCADE = cv2.CascadeClassifier(smile_cascade_path)
except Exception as sc_err:
    print(f"[WARNING] Could not load smile cascade: {sc_err}")

def detect_view(request):
    """Render facial emotion detection view (webcam & upload)"""
    return render(request, 'facial_emotion/detect.html')

@csrf_exempt
def detect_emotion_api(request):
    """API endpoint to receive and analyze webcam frame or uploaded image"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'POST method required'}, status=405)

    try:
        frame = None
        raw_bytes = None
        
        # Check if base64 frame sent via JSON or POST
        image_data = request.POST.get('image_data')
        if image_data:
            if ',' in image_data:
                image_data = image_data.split(',')[1]
            raw_bytes = base64.b64decode(image_data)
        elif 'image_file' in request.FILES:
            raw_bytes = request.FILES['image_file'].read()

        if not raw_bytes:
            return JsonResponse({'success': False, 'message': 'No image data received'}, status=400)

        # Decode image cleanly
        nparr = np.frombuffer(raw_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            return JsonResponse({'success': False, 'message': 'Could not decode image format'}, status=400)

        # Check for pitch black or covered camera frames
        brightness = float(frame.mean())
        if brightness < 12.0:
            return JsonResponse({
                'success': False,
                'message': 'Image is too dark or camera is covered. Please ensure adequate room lighting and face the camera.'
            }, status=422)

        dominant_emotion = 'neutral'
        confidence = 70.0
        all_emotions = {
            'angry': 5.0, 'disgust': 2.0, 'fear': 3.0,
            'happy': 10.0, 'sad': 5.0, 'surprise': 5.0, 'neutral': 70.0
        }
        face_detected = False
        detected_region = {}

        if DEEPFACE_AVAILABLE:
            results = None
            h, w = frame.shape[:2]

            # Stage 1: Try Deep Learning SSD face detector with 25% margin
            try:
                results = DeepFace.analyze(
                    img_path=frame,
                    actions=['emotion'],
                    enforce_detection=True,
                    detector_backend='ssd',
                    expand_percentage=25
                )
                print("[INFO] Face detected using SSD detector")
            except Exception as ssd_err:
                print(f"[INFO] SSD face detector fallback: {ssd_err}")
                # Stage 2: Fall back to OpenCV Haar cascade with 20% margin
                try:
                    results = DeepFace.analyze(
                        img_path=frame,
                        actions=['emotion'],
                        enforce_detection=True,
                        detector_backend='opencv',
                        expand_percentage=20
                    )
                    print("[INFO] Face detected using OpenCV Haar detector")
                except Exception as cv_err:
                    print(f"[INFO] OpenCV detector found no face: {cv_err}")
                    results = None

            if results and len(results) > 0:
                primary = results[0]
                detected_region = primary.get('region', {})
                rw = detected_region.get('w', 0)
                rh = detected_region.get('h', 0)

                # Validate that detected region is an actual face crop, not full uncropped image
                if rw < (w - 10) and rh < (h - 10) and rw >= 25 and rh >= 25:
                    face_detected = True
                    dominant_emotion = str(primary.get('dominant_emotion', 'neutral')).lower()
                    raw_scores = primary.get('emotion', {})
                    if raw_scores:
                        all_emotions = {k.lower(): float(v) for k, v in raw_scores.items()}
                        confidence = float(all_emotions.get(dominant_emotion, 70.0))

                    # Stage 3: Auxiliary smile verification on mouth region
                    if SMILE_CASCADE is not None:
                        try:
                            rx = max(0, detected_region.get('x', 0))
                            ry = max(0, detected_region.get('y', 0))
                            face_crop = frame[ry:min(h, ry+rh), rx:min(w, rx+rw)]
                            if face_crop.size > 0:
                                gray_face = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
                                # Lower half of face contains mouth
                                mouth_roi = gray_face[int(rh * 0.45):, :]
                                if mouth_roi.size > 0:
                                    smiles = SMILE_CASCADE.detectMultiScale(mouth_roi, scaleFactor=1.35, minNeighbors=10)
                                    if len(smiles) > 0:
                                        print(f"[INFO] Smile detected in mouth region: {len(smiles)} hits")
                                        # If smiling was detected, boost happy if FER CNN misclassified it as neutral/sad/fear
                                        if all_emotions.get('happy', 0) < 50.0:
                                            all_emotions['happy'] = max(all_emotions.get('happy', 0) + 50.0, 70.0)
                                            tot = sum(all_emotions.values())
                                            all_emotions = {k: (v / tot) * 100 for k, v in all_emotions.items()}
                                            dominant_emotion = max(all_emotions, key=all_emotions.get)
                                            confidence = float(all_emotions[dominant_emotion])
                        except Exception as smile_err:
                            print(f"[WARNING] Smile verification error: {smile_err}")

                    print(f"[INFO] Face analysis success: {dominant_emotion} ({confidence:.1f}%)")

        if not face_detected:
            return JsonResponse({
                'success': False,
                'message': 'No face detected in the image. Please make sure your camera is active, face is well-lit, and directly facing the camera.'
            }, status=422)

        # Map emotion names
        emotion_map = {'fearful': 'fear'}
        dominant_emotion = emotion_map.get(dominant_emotion, dominant_emotion)

        # Save record to database
        user_obj = request.user if request.user.is_authenticated else None
        saved_instance = FacialEmotionAnalysis(
            user=user_obj,
            detected_emotion=dominant_emotion,
            confidence_score=confidence,
            all_predictions=all_emotions
        )
        
        # Save image file
        uid = request.user.id if request.user.is_authenticated else 'guest'
        file_name = f"face_{uid}_{np.random.randint(10000, 99999)}.jpg"
        saved_instance.image.save(file_name, ContentFile(raw_bytes), save=True)

        # Dynamic caption & recommendations
        caption = get_random_caption(dominant_emotion)
        save_caption_history(user_obj, dominant_emotion, 'facial', caption)
        recommendations = get_recommendations_for_emotion(dominant_emotion)

        if user_obj:
            try:
                from user_dashboard.models import MoodLog
                MoodLog.objects.create(
                    user=user_obj,
                    emotion=dominant_emotion,
                    confidence=confidence,
                    source='facial'
                )
            except Exception as ml_err:
                print(f"[WARNING] Could not save MoodLog: {ml_err}")

        return JsonResponse({
            'success': True,
            'emotion': dominant_emotion,
            'confidence': round(confidence, 1),
            'caption': caption,
            'recommendations': {
                'mood_title': recommendations.get('mood_title'),
                'quote': recommendations.get('quote'),
                'exercise': recommendations.get('wellness', {}).get('exercise'),
                'music': recommendations.get('music', [])[:2]
            },
            'all_predictions': {k: round(v, 1) for k, v in all_emotions.items()}
        })

    except Exception as e:
        tb = traceback.format_exc()
        print(f"[ERROR] Facial analysis error: {e}")
        return JsonResponse({'success': False, 'message': f'Analysis error: {str(e)}'}, status=500)

@login_required
def history_view(request):
    """View past facial emotion detection records"""
    analyses = FacialEmotionAnalysis.objects.filter(user=request.user).order_by('-created_at')[:50]
    return render(request, 'facial_emotion/history.html', {'analyses': analyses})
