from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Collect, Payment


def display_name(user):
    return user.get_full_name() or user.get_username()


class PaymentSerializer(serializers.ModelSerializer):
    donor_name = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = ['id', 'collect', 'donor_name', 'amount', 'created_at']
        read_only_fields = ['created_at']

    def get_donor_name(self, payment):
        return display_name(payment.donor)

    def validate_collect(self, collect):
        if self.instance and collect.pk != self.instance.collect_id:
            raise serializers.ValidationError('Сбор для существующего взноса изменить нельзя.')
        return collect


class CollectSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    collected_amount = serializers.DecimalField(
        max_digits=24, decimal_places=2, read_only=True, default=Decimal('0.00'),
    )
    donor_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Collect
        fields = [
            'id', 'author', 'author_name', 'title', 'occasion', 'description',
            'target_amount', 'collected_amount', 'donor_count', 'cover', 'ends_at', 'created_at',
        ]
        read_only_fields = ['author', 'created_at']

    def get_author_name(self, collect):
        return display_name(collect.author)

    def validate_ends_at(self, ends_at):
        if ends_at <= timezone.now() and (self.instance is None or ends_at != self.instance.ends_at):
            raise serializers.ValidationError('Дата завершения должна быть в будущем.')
        return ends_at


class CollectDetailSerializer(CollectSerializer):
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta(CollectSerializer.Meta):
        fields = [*CollectSerializer.Meta.fields, 'payments']
