from django.db import models
from django.contrib.auth.models import User

class CaptionHistory(models.Model):
    MODE_CHOICES = [
        ('voice', 'Voice'),
        ('facial', 'Facial'),
        ('text', 'Text'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='caption_histories', null=True, blank=True)
    emotion = models.CharField(max_length=50)
    mode = models.CharField(max_length=20, choices=MODE_CHOICES, default='voice')
    caption = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'caption_histories'
        ordering = ['-created_at']
        
    def __str__(self):
        username = self.user.username if self.user else "Guest"
        return f"{username} - {self.emotion} ({self.mode})"

class MoodLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mood_logs', null=True, blank=True)
    emotion = models.CharField(max_length=50)
    confidence = models.FloatField(default=0.0)
    source = models.CharField(max_length=20, default='voice') # 'voice', 'facial'
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'mood_logs'
        ordering = ['-created_at']
