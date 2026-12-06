import json
from django.db import models

class Machine(models.Model):
    name = models.CharField(max_length=120)
    sensor = models.CharField(max_length=60, default="vibration")
    readings = models.TextField(default="[]")   # JSON list of floats
    created_at = models.DateTimeField(auto_now_add=True)

    def values(self):
        return json.loads(self.readings)
