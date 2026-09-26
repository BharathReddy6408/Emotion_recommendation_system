import os
from django.conf import settings
from hume import HumeClient
from hume.expression_measurement.batch import Models
import traceback

class HumeEmotionAnalyzer:
    def __init__(self):
        self.api_key = getattr(settings, 'HUME_API_KEY', None)
        if not self.api_key:
            print("[WARNING] Hume API Key not found in settings. Falling back to environment variable.")
            self.api_key = os.environ.get('HUME_API_KEY')
        
        if self.api_key:
            self.client = HumeClient(api_key=self.api_key)
            print("[INFO] Hume AI analyzer initialized")
        else:
            print("[ERROR] Hume API Key missing. Analyzer will fail.")
            self.client = None

    def analyze_emotion(self, audio_path):
        """Analyze emotion using Hume AI Batch API"""
        if not self.client:
            print("[ERROR] Hume client not initialized")
            return None
            
        try:
            print(f"Hume AI: Starting analysis for {audio_path}")
            if not os.path.exists(audio_path):
                print(f"[ERROR] File not found: {audio_path}")
                return None
                
            # Submit job
            print("Hume AI: Submitting batch job...")
            job = self.client.expression_measurement.batch.submit_job(
                files=[audio_path],
                models=Models(prosody={})
            )
            
            print(f"Hume AI: Job submitted (ID: {job.id}). Waiting for completion...")
            results = job.await_complete()
            
            # Check results structure
            if not results or len(results) == 0:
                print("[ERROR] Hume AI returned empty results")
                return None
                
            # Deeply nested parsing with safety checks
            try:
                # Structure: List[FileResult] -> results -> predictions -> List[PredictionResult] -> models -> prosody -> grouped_predictions -> List[GroupedPrediction] -> predictions
                file_results = results[0].get('results', {})
                predictions_list = file_results.get('predictions', [])
                
                if not predictions_list:
                    print("[ERROR] No predictions in Hume response")
                    return None
                    
                prosody_data = predictions_list[0].get('models', {}).get('prosody', {})
                grouped_preds = prosody_data.get('grouped_predictions', [])
                
                if not grouped_preds:
                    print("[ERROR] No prosody grouped predictions found")
                    return None
                    
                actual_predictions = grouped_preds[0].get('predictions', [])
                
                if not actual_predictions:
                    print("[ERROR] No voice segments detected in audio")
                    return None
                    
                # Continue with aggregation
                all_emotions_detected = []
                for segment in actual_predictions:
                    emotions = segment.get('emotions', [])
                    if emotions:
                        # Sort by score
                        sorted_emotions = sorted(emotions, key=lambda x: x['score'], reverse=True)
                        all_emotions_detected.append(sorted_emotions[0])
                
                if not all_emotions_detected:
                    return None
                    
                # Dominant emotion
                dominant = max(all_emotions_detected, key=lambda x: x['score'])
                
            except (KeyError, IndexError, TypeError) as parse_error:
                print(f"[ERROR] Error parsing Hume response: {parse_error}")
                print(f"DEBUG Response: {results}")
                return None

            # Map Hume emotions to standard ones
            hume_to_std = {
                'Admiration': 'happy', 'Adoration': 'happy', 'Amusement': 'happy',
                'Anger': 'angry', 'Anxiety': 'fear', 'Awe': 'surprise',
                'Calmness': 'neutral', 'Concentration': 'neutral', 'Contentment': 'happy',
                'Disappointment': 'sad', 'Disgust': 'disgust', 'Distress': 'sad',
                'Excitement': 'happy', 'Fear': 'fear', 'Joy': 'happy',
                'Love': 'happy', 'Sadness': 'sad', 'Surprise (negative)': 'surprise',
                'Surprise (positive)': 'surprise', 'Triumph': 'happy'
            }
            
            mapped_emotion = hume_to_std.get(dominant['name'], 'neutral')
            confidence = dominant['score']
            
            mapped_all = {
                'happy': 0.0, 'sad': 0.0, 'angry': 0.0, 'fear': 0.0, 
                'disgust': 0.0, 'surprise': 0.0, 'neutral': 0.0
            }
            
            for segment in all_emotions_detected:
                std_name = hume_to_std.get(segment['name'], 'neutral')
                if std_name in mapped_all:
                    mapped_all[std_name] = max(mapped_all[std_name], segment['score'])
            
            print(f"[SUCCESS] {mapped_emotion} ({confidence:.1%})")
            
            return {
                'emotion': mapped_emotion,
                'confidence': confidence,
                'all_predictions': mapped_all,
                'raw_hume_emotion': dominant['name']
            }
            
        except Exception as e:
            print(f"[CRITICAL ERROR] Hume AI Critical Failure: {str(e)}")
            traceback.print_exc()
            return None
