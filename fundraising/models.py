from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models


def cover_path(instance, filename):
    return f'covers/{uuid4().hex}{Path(filename).suffix.lower()}'


class Collect(models.Model):
    class Occasion(models.TextChoices):
        BIRTHDAY = 'birthday', 'День рождения'
        WEDDING = 'wedding', 'Свадьба'
        GIFT = 'gift', 'Подарок'
        OTHER = 'other', 'Другое'

    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='collections')
    title = models.CharField(max_length=150)
    occasion = models.CharField(max_length=20, choices=Occasion.choices)
    description = models.TextField()
    target_amount = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    cover = models.ImageField(
        upload_to=cover_path, validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp', 'gif'])],
    )
    ends_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at', '-pk')
        constraints = [
            models.CheckConstraint(
                condition=models.Q(target_amount__isnull=True) | models.Q(target_amount__gt=0),
                name='positive_collect_target',
            ),
        ]

    def __str__(self):
        return self.title


class Payment(models.Model):
    collect = models.ForeignKey(Collect, on_delete=models.CASCADE, related_name='payments')
    donor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='donations')
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at', '-pk')
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name='positive_payment')]
        indexes = [models.Index(fields=['collect', '-created_at', '-id'])]

    def __str__(self):
        return f'{self.amount} · {self.collect}'
