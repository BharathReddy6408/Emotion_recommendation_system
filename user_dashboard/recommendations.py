"""
Emotion Recommendation Engine
Provides personalized multimedia, wellness, and activity recommendations based on analyzed emotion.
"""

RECOMMENDATIONS = {
    'happy': {
        'mood_title': 'Joyful & Energized',
        'badge_class': 'bg-success',
        'color': '#28a745',
        'quote': '“Happiness is not something readymade. It comes from your own actions.” – Dalai Lama',
        'music': [
            {'title': 'Feel-Good Pop & Indie Vibes', 'genre': 'Upbeat / Indie Pop', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DXdPec7aLTmlC', 'desc': 'High-energy tunes to celebrate your joyful mood!'},
            {'title': 'Sunny Acoustic Mornings', 'genre': 'Acoustic / Folk', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX50knVb6Q5aP', 'desc': 'Bright, cheerful strings to keep smiling.'},
            {'title': 'Dance Party Classics', 'genre': 'Dance / Funk', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX4dyzvuaRJ0n', 'desc': 'Get moving and let the dopamine flow.'}
        ],
        'activities': [
            {'name': 'Share the Joy', 'desc': 'Send a sincere compliment or appreciation text to a friend or colleague.'},
            {'name': 'Creative Expression', 'desc': 'Channel your positive momentum into writing, drawing, or brainstorming ideas.'},
            {'name': 'Physical Movement', 'desc': 'Go for a brisk walk in the sunshine or do a quick celebratory dance.'}
        ],
        'wellness': {
            'exercise': 'Gratitude Journaling',
            'guide': 'Jot down 3 specific things you are grateful for right now to cement this positive state.'
        }
    },
    'sad': {
        'mood_title': 'Gentle Care & Upliftment',
        'badge_class': 'bg-primary',
        'color': '#0d6efd',
        'quote': '“Even the darkest night will end and the sun will rise.” – Victor Hugo',
        'music': [
            {'title': 'Peaceful Piano & Healing Strings', 'genre': 'Neoclassical Piano', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX4sWSpwq3LiO', 'desc': 'Soothing acoustic frequencies to ease the soul.'},
            {'title': 'Comforting Warm Acoustic', 'genre': 'Acoustic / Warm Lo-Fi', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M', 'desc': 'Warm, reassuring acoustic harmonies.'},
            {'title': 'Mood Booster Anthems', 'genre': 'Uplifting Pop', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX3rxVfibe1L0', 'desc': 'Gentle encouragement to lift your spirits.'}
        ],
        'activities': [
            {'name': 'Warm Beverage Ritual', 'desc': 'Brew a cup of green tea or hot cocoa and savor the warmth slowly.'},
            {'name': 'Fresh Air Exposure', 'desc': 'Step outside for 5–10 minutes. Natural light stimulates serotonin synthesis.'},
            {'name': 'Watch Something Heartwarming', 'desc': 'Watch a short comedy sketch, wholesome animal clip, or comforting show.'}
        ],
        'wellness': {
            'exercise': 'Gentle 4-4-4 Grounding Breath',
            'guide': 'Inhale comfort for 4 seconds, hold gently for 4 seconds, exhale tension for 4 seconds. Repeat 5 times.'
        }
    },
    'angry': {
        'mood_title': 'Soothing Reset & Calming',
        'badge_class': 'bg-danger',
        'color': '#dc3545',
        'quote': '“For every minute you remain angry, you give up sixty seconds of peace of mind.” – Ralph Waldo Emerson',
        'music': [
            {'title': 'Ambient Ocean & Rain Waves', 'genre': 'Nature Sounds / Ambient', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX4PP3DA4J0N8', 'desc': 'Calming soundscapes that naturally reduce heart rate.'},
            {'title': 'Deep Theta Wave Meditation', 'genre': 'Binaural / Meditative', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DWZqd5JICZI0u', 'desc': 'Sonic frequencies scientifically tuned to cool nervous tension.'},
            {'title': 'Soft Classical Melodies', 'genre': 'Baroque / Classical', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DWWEJlAGA9gs0', 'desc': 'Structured acoustic harmony for mental clarity.'}
        ],
        'activities': [
            {'name': 'Somatic Release', 'desc': 'Do 15 pushups, stretch your shoulders, or squeeze a stress ball to discharge physical adrenaline.'},
            {'name': 'Cold Splash Technique', 'desc': 'Splash cool water on your face. This activates the mammalian dive reflex to drop heart rate.'},
            {'name': 'Non-Judgmental Brain Dump', 'desc': 'Write down your raw feelings on a scrap piece of paper, then tear it up safely.'}
        ],
        'wellness': {
            'exercise': 'Physiological Sigh (Huberman Reset)',
            'guide': 'Take two quick deep inhales through your nose, followed by a long, slow exhale through your mouth. Repeat 3 times.'
        }
    },
    'fear': {
        'mood_title': 'Grounding & Reassurance',
        'badge_class': 'bg-warning text-dark',
        'color': '#ffc107',
        'quote': '“You don’t have to control your thoughts. You just have to stop letting them control you.” – Dan Millman',
        'music': [
            {'title': 'Calm Lo-Fi Beats', 'genre': 'Chillhop / Lo-Fi', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DXdLEN7aqioXM', 'desc': 'Steady, reassuring beats that bring comfort.'},
            {'title': 'Weightless Ambient Healing', 'genre': 'Ambient / Drone', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX3Ogo9pFvBkY', 'desc': 'Gentle sound pads designed to relieve acute anxiety.'},
            {'title': 'Zen Garden Acoustic', 'genre': 'Meditation', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX1s9knjP51Oa', 'desc': 'Slow, grounding tempo to anchor your thoughts.'}
        ],
        'activities': [
            {'name': '5-4-3-2-1 Sensory Grounding', 'desc': 'Name 5 things you see, 4 you can touch, 3 you hear, 2 you smell, and 1 you taste.'},
            {'name': 'Shoulder Drop & Jaw Release', 'desc': 'Consciously drop your shoulders away from your ears and unclench your jaw.'},
            {'name': 'Hydrate Slowly', 'desc': 'Drink a full glass of room-temperature water sip by sip.'}
        ],
        'wellness': {
            'exercise': '4-7-8 Nervous System Relaxer',
            'guide': 'Inhale quietly through nose for 4s, hold breath for 7s, exhale completely through mouth for 8s.'
        }
    },
    'disgust': {
        'mood_title': 'Mind Clearing & Refreshment',
        'badge_class': 'bg-secondary',
        'color': '#6c757d',
        'quote': '“Clutter in your physical or mental space clouds your vision. Cleanse and renew.”',
        'music': [
            {'title': 'Clean Instrumental Focus', 'genre': 'Minimalist Beats', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DXdLenL6H58m8', 'desc': 'Clean, crisp electronic rhythms to declutter the mind.'},
            {'title': 'Forest & Waterfall Mist', 'genre': 'Nature Ambience', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX4wG1zgR8v1T', 'desc': 'Purifying natural sounds to refresh your perspective.'}
        ],
        'activities': [
            {'name': 'Physical Tidy Up', 'desc': 'Quickly clear your immediate desk or workspace for 3 minutes to regain order.'},
            {'name': 'Aromatherapy or Mint', 'desc': 'Enjoy a drop of peppermint essential oil or a fresh mint for sensory cleansing.'},
            {'name': 'Change Your Environment', 'desc': 'Move to a different room or step out onto a balcony for fresh air.'}
        ],
        'wellness': {
            'exercise': 'Mindful Posture Reset',
            'guide': 'Stand tall, roll your shoulders back 5 times, take three cleansing breaths, and shake out your hands.'
        }
    },
    'surprise': {
        'mood_title': 'Curious & Dynamic',
        'badge_class': 'bg-info text-dark',
        'color': '#0dcaf0',
        'quote': '“Expect the unexpected, and whenever possible, be the unexpected.” – Lynda Barry',
        'music': [
            {'title': 'Electro-Swing & Dynamic Grooves', 'genre': 'Electro-Swing', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX0AMs5w9jh0B', 'desc': 'Exciting rhythms matching your elevated arousal.'},
            {'title': 'Cinematic Soundtracks', 'genre': 'Orchestral Score', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX1tz6EDao8it', 'desc': 'Epic compositions for moments of wonder.'}
        ],
        'activities': [
            {'name': 'Investigate & Learn', 'desc': 'Dive into whatever sparked this surprise! Curiosity drives breakthroughs.'},
            {'name': 'Capture the Insight', 'desc': 'Write down your immediate spontaneous realization before it fades.'}
        ],
        'wellness': {
            'exercise': 'Deep Mindful Pause',
            'guide': 'Take a slow, deep breath to let your nervous system integrate the sudden stimulation.'
        }
    },
    'neutral': {
        'mood_title': 'Centered & Productive',
        'badge_class': 'bg-dark',
        'color': '#212529',
        'quote': '“Calmness of mind is one of the beautiful jewels of wisdom.” – James Allen',
        'music': [
            {'title': 'Deep Focus Lo-Fi Coding & Study', 'genre': 'Lo-Fi Chillhop', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX8Uebhn9wzrS', 'desc': 'Ideal background frequency for concentration and flow state.'},
            {'title': 'Brain Food Deep Concentration', 'genre': 'Electronic Focus', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DXdLEN7aqioXM', 'desc': 'Smooth rhythmic patterns for uninterrupted workflow.'},
            {'title': 'Peaceful Piano Focus', 'genre': 'Modern Classical', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX4sWSpwq3LiO', 'desc': 'Minimalist melodies that soothe without distraction.'}
        ],
        'activities': [
            {'name': 'Deep Work Sprint', 'desc': 'Take advantage of this balanced state to tackle your highest priority task.'},
            {'name': 'Read & Learn', 'desc': 'Read 10 pages of a book or an insightful article with maximum clarity.'},
            {'name': 'Plan Ahead', 'desc': 'Review your weekly goals and organize upcoming milestones without bias.'}
        ],
        'wellness': {
            'exercise': 'Box Breathing (Navy SEAL Method)',
            'guide': 'Inhale 4s, Hold 4s, Exhale 4s, Hold empty 4s. Repeat 4 cycles to lock in razor-sharp focus.'
        }
    },
    'calm': {
        'mood_title': 'Tranquil & Serene',
        'badge_class': 'bg-success',
        'color': '#198754',
        'quote': '“Peace comes from within. Do not seek it without.” – Buddha',
        'music': [
            {'title': 'Sleep & Serenity Soundscapes', 'genre': 'Ambient / Meditation', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DWZd79rJ6a7lp', 'desc': 'Dreamy tones to prolong your state of inner tranquility.'},
            {'title': 'Morning Acoustic Meditation', 'genre': 'Acoustic Guitar', 'url': 'https://open.spotify.com/playlist/37i9dQZF1DX50knVb6Q5aP', 'desc': 'Warm strings welcoming gentle calm.'}
        ],
        'activities': [
            {'name': 'Sip Herbal Tea', 'desc': 'Enjoy chamomile or lavender tea in silence.'},
            {'name': 'Light Stretches', 'desc': 'Unwind with 5 minutes of gentle yoga or spinal twists.'}
        ],
        'wellness': {
            'exercise': 'Mindful Body Scan',
            'guide': 'Close your eyes and slowly scan from your toes to the crown of your head, savoring total relaxation.'
        }
    }
}

def get_recommendations_for_emotion(emotion):
    """Retrieve full recommendation bundle for a given emotion"""
    key = str(emotion).lower().strip()
    if key == 'fearful':
        key = 'fear'
    return RECOMMENDATIONS.get(key, RECOMMENDATIONS['neutral'])
