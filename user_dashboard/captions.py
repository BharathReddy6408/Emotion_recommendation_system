import random
from .models import CaptionHistory

CAPTIONS = {
    'happy': [
        "Your radiance is contagious! Keep spreading that positive energy.",
        "A joyful heart makes a cheerful countenance. Enjoy every moment of today!",
        "Happiness detected! Channel this vibrancy into your creative pursuits.",
        "Your optimistic tone brightens the room. Keep shining bright!",
        "Pure joy and optimism detected! Celebrate the small wins."
    ],
    'sad': [
        "It's completely okay to feel low sometimes. Take a gentle breath and be kind to yourself.",
        "Tough days make the good ones brighter. This moment will pass.",
        "Low energy detected. Give yourself permission to pause and recharge.",
        "Remember: Even the heaviest storms run out of rain. You are stronger than you think.",
        "Take things one step at a time today. You're doing the best you can."
    ],
    'angry': [
        "High tension detected. Step back, breathe in deeply for 4 seconds, and exhale slowly.",
        "Anger is energy asking for understanding. Channel it with calm intention.",
        "Take a brief mental timeout. Reset your nervous system with slow breathing.",
        "Pause before responding. Clarity comes when the heat subsides.",
        "You have the power to stay centered even in stormy waters."
    ],
    'fear': [
        "Uncertainty can be intimidating, but you have overcome every challenge before.",
        "Ground yourself in the present moment: feel your feet on the floor and breathe.",
        "Anxiety is just anticipation looking for safety. You are safe and in control.",
        "Courage doesn't mean no fear; it means moving forward with calm resolve.",
        "Deep, steady breathing will calm your physiological arousal."
    ],
    'fearful': [
        "Uncertainty can be intimidating, but you have overcome every challenge before.",
        "Ground yourself in the present moment: feel your feet on the floor and breathe.",
        "Anxiety is just anticipation looking for safety. You are safe and in control.",
        "Courage doesn't mean no fear; it means moving forward with calm resolve.",
        "Deep, steady breathing will calm your physiological arousal."
    ],
    'disgust': [
        "Frustration or aversion noticed. Shift your focus toward things that inspire you.",
        "Acknowledge the distaste and gracefully redirect your focus.",
        "Reset your perspective by engaging with something refreshing.",
        "Cleanse your mental slate with a brief stretch or sip of cool water."
    ],
    'surprise': [
        "Curiosity and wonder detected! Embrace the unexpected.",
        "Surprise opens our minds to new perspectives and discoveries.",
        "High mental alertness detected! Harness this sharp focus.",
        "The unexpected often brings the most memorable opportunities."
    ],
    'neutral': [
        "Balanced, steady baseline detected. A great state for clear thinking and focus.",
        "Calm and centered. You are poised for high productivity.",
        "A balanced mind is a fertile ground for rational, great decisions.",
        "Grounding baseline present. A wonderful time to learn or reflect."
    ],
    'calm': [
        "Serenity and peace detected. Savor this tranquility.",
        "Your peaceful presence brings calm to everything you do.",
        "Inner peace is your superpower. Maintain this soothing rhythm.",
        "A calm mind sees solutions where others see obstacles."
    ]
}

def get_random_caption(emotion):
    """Returns a dynamic, uplifting caption based on emotion"""
    emotion_key = str(emotion).lower().strip()
    caption_list = CAPTIONS.get(emotion_key, CAPTIONS.get('neutral'))
    return random.choice(caption_list)

def save_caption_history(user, emotion, mode, caption):
    """Saves caption history entry in the database"""
    try:
        if user and user.is_authenticated:
            return CaptionHistory.objects.create(
                user=user,
                emotion=emotion,
                mode=mode,
                caption=caption
            )
    except Exception as e:
        print(f"[WARNING] Could not save caption history: {e}")
    return None
