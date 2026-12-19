from decimal import Decimal

from django.db import transaction
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import BasePermission, IsAuthenticatedOrReadOnly, SAFE_METHODS
from rest_framework.viewsets import ModelViewSet

from .models import Collect, Payment
from .serializers import CollectDetailSerializer, CollectSerializer, PaymentSerializer


class OwnerOrAdministrator(BasePermission):
    def has_object_permission(self, request, view, obj):
        return (
            request.method in SAFE_METHODS
            or request.user.is_superuser
            or getattr(obj, view.owner_field) == request.user.pk
        )


class CollectViewSet(ModelViewSet):
    permission_classes = [IsAuthenticatedOrReadOnly, OwnerOrAdministrator]
    owner_field = 'author_id'

    def get_queryset(self):
        queryset = Collect.objects.select_related('author').annotate(
            collected_amount=Sum('payments__amount', default=Decimal('0.00')),
            donor_count=Count('payments__donor', distinct=True),
        ).order_by('-created_at', '-pk')
        if self.action == 'retrieve':
            return queryset.prefetch_related('payments__donor')
        return queryset

    def get_serializer_class(self):
        return CollectDetailSerializer if self.action == 'retrieve' else CollectSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class PaymentViewSet(ModelViewSet):
    permission_classes = [IsAuthenticatedOrReadOnly, OwnerOrAdministrator]
    serializer_class = PaymentSerializer
    owner_field = 'donor_id'

    def get_queryset(self):
        payments = Payment.objects.select_related('donor')
        if self.action == 'list' and 'collect' in self.request.query_params:
            identifier = serializers.IntegerField(min_value=1).run_validation(self.request.query_params['collect'])
            payments = payments.filter(collect_id=identifier)
        return payments

    @transaction.atomic
    def perform_create(self, serializer):
        collect = get_object_or_404(Collect.objects.select_for_update(), pk=serializer.validated_data['collect'].pk)
        if collect.ends_at <= timezone.now():
            raise serializers.ValidationError({'collect': 'Этот сбор уже завершён.'})
        serializer.save(donor=self.request.user, collect=collect)
