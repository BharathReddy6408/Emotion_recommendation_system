from django.db import models
from django.contrib.auth.models import User

class FacialEmotionAnalysis(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='facial_analyses', null=True, blank=True)
    image = models.ImageField(upload_to='facial_captures/', null=True, blank=True)
    detected_emotion = models.CharField(max_length=50)
    confidence_score = models.FloatField(default=0.0)
    all_predictions = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'facial_emotion_analyses'
        ordering = ['-created_at']

    def __str__(self):
        username = self.user.username if self.user else "Guest"
        return f"{username} - {self.detected_emotion} ({self.confidence_score:.1f}%)"
