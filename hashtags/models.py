
from django.db import models


class Hashtag(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ("id",)

    def __str__(self):
        return self.name
