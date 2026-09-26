from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count
from .models import CaptionHistory, MoodLog
from .recommendations import get_recommendations_for_emotion
from voice_emotion.models import VoiceEmotionAnalysis
import json
def home_view(request):
    """Modern landing page for Emotion AI Recommendation System"""
    sample_emotions = ['happy', 'neutral', 'sad', 'angry', 'fear', 'calm']
    samples = {emo: get_recommendations_for_emotion(emo) for emo in sample_emotions}
    
    total_analyses = VoiceEmotionAnalysis.objects.count()
    try:
        from facial_emotion.models import FacialEmotionAnalysis
        total_analyses += FacialEmotionAnalysis.objects.count()
    except Exception:
        pass

    context = {
        'samples': samples,
        'total_analyses': total_analyses,
    }
    return render(request, 'home.html', context)

def register_view(request):
    if request.user.is_authenticated:
        return redirect('user_dashboard:dashboard')
        
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        
        if not username or not password:
            messages.error(request, 'Username and password are required.')
            return render(request, 'user_dashboard/register.html')
            
        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'user_dashboard/register.html', {'username': username, 'email': email})
            
        if User.objects.filter(username=username).exists():
            messages.error(request, f'Username "{username}" is already taken.')
            return render(request, 'user_dashboard/register.html', {'email': email})
            
        user = User.objects.create_user(username=username, email=email, password=password)
        login(request, user)
        messages.success(request, f'Welcome, {username}! Your account has been created.')
        return redirect('user_dashboard:dashboard')
        
    return render(request, 'user_dashboard/register.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('user_dashboard:dashboard')
        
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {username}!')
            next_url = request.GET.get('next') or 'user_dashboard:dashboard'
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')
            
    return render(request, 'user_dashboard/login.html')

def logout_view(request):
    logout(request)
    messages.info(request, 'You have been successfully logged out.')
    return redirect('user_dashboard:login')

@login_required
def dashboard_view(request):
    # Fetch recent voice analyses
    voice_analyses = VoiceEmotionAnalysis.objects.filter(user=request.user).order_by('-analyzed_at')[:10]
    total_voice = VoiceEmotionAnalysis.objects.filter(user=request.user).count()
    
    # Try fetching facial emotion analyses if table exists
    facial_analyses = []
    total_facial = 0
    try:
        from facial_emotion.models import FacialEmotionAnalysis
        facial_analyses = FacialEmotionAnalysis.objects.filter(user=request.user).order_by('-created_at')[:10]
        total_facial = FacialEmotionAnalysis.objects.filter(user=request.user).count()
    except Exception:
        pass
        
    # Determine dominant / latest emotion
    latest_emotion = 'neutral'
    latest_confidence = 0.0
    latest_source = 'None'
    
    if voice_analyses.exists():
        first_voice = voice_analyses.first()
        latest_emotion = first_voice.detected_emotion
        latest_confidence = first_voice.confidence_score
        latest_source = 'Voice'
        
    if facial_analyses and len(facial_analyses) > 0:
        first_facial = facial_analyses[0]
        # Compare timestamp if both exist
        if not voice_analyses.exists() or first_facial.created_at > first_voice.analyzed_at:
            latest_emotion = first_facial.detected_emotion
            latest_confidence = first_facial.confidence_score
            latest_source = 'Facial'
            
    # Calculate emotion breakdown for charts
    emotion_counts = {}
    for va in VoiceEmotionAnalysis.objects.filter(user=request.user):
        e = va.detected_emotion.lower()
        emotion_counts[e] = emotion_counts.get(e, 0) + 1
        
    if facial_analyses:
        from facial_emotion.models import FacialEmotionAnalysis
        for fa in FacialEmotionAnalysis.objects.filter(user=request.user):
            e = fa.detected_emotion.lower()
            emotion_counts[e] = emotion_counts.get(e, 0) + 1
            
    # Default chart data if empty
    if not emotion_counts:
        chart_labels = ['Happy', 'Neutral', 'Sad', 'Calm']
        chart_data = [0, 0, 0, 0]
    else:
        chart_labels = [k.capitalize() for k in emotion_counts.keys()]
        chart_data = list(emotion_counts.values())
        
    # Fetch curated recommendations for current mood
    recommendations = get_recommendations_for_emotion(latest_emotion)
    
    # Recent dynamic captions
    recent_captions = CaptionHistory.objects.filter(user=request.user).order_by('-created_at')[:5]

    context = {
        'total_analyses': total_voice + total_facial,
        'total_voice': total_voice,
        'total_facial': total_facial,
        'latest_emotion': latest_emotion,
        'latest_confidence': latest_confidence,
        'latest_source': latest_source,
        'voice_analyses': voice_analyses,
        'facial_analyses': facial_analyses,
        'recommendations': recommendations,
        'recent_captions': recent_captions,
        'chart_labels_json': json.dumps(chart_labels),
        'chart_data_json': json.dumps(chart_data),
    }
    return render(request, 'user_dashboard/dashboard.html', context)

@login_required
def recommendations_view(request):
    """Dedicated recommendation explorer page"""
    selected_emotion = request.GET.get('emotion', '').lower().strip()
    
    if not selected_emotion:
        # Default to user's most recent detected emotion across both voice and face
        latest_voice = VoiceEmotionAnalysis.objects.filter(user=request.user).order_by('-analyzed_at').first()
        latest_facial = None
        try:
            from facial_emotion.models import FacialEmotionAnalysis
            latest_facial = FacialEmotionAnalysis.objects.filter(user=request.user).order_by('-created_at').first()
        except Exception:
            pass

        if latest_voice and latest_facial:
            if latest_facial.created_at > latest_voice.analyzed_at:
                selected_emotion = latest_facial.detected_emotion
            else:
                selected_emotion = latest_voice.detected_emotion
        elif latest_facial:
            selected_emotion = latest_facial.detected_emotion
        elif latest_voice:
            selected_emotion = latest_voice.detected_emotion
        else:
            selected_emotion = 'happy'
        
    recommendations = get_recommendations_for_emotion(selected_emotion)
    available_emotions = ['happy', 'sad', 'angry', 'fear', 'disgust', 'surprise', 'neutral', 'calm']
    
    return render(request, 'user_dashboard/recommendations.html', {
        'selected_emotion': selected_emotion,
        'recommendations': recommendations,
        'available_emotions': available_emotions,
    })
