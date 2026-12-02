"""
The logged-in seller's own commission: their wallet balance, their own
ledger (cursor-paginated), and the rate that actually applies to them per
catalog type. Read-only everywhere — a seller never creates a Withdrawal or
CommissionPayment themselves; an admin does, against their events (see
apps.commission.admin_api)."""

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, viewsets
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.permissions import IsActiveVerifiedSellerActor
from apps.core.pagination import DefaultCursorPagination

from ..filters import CommissionEventFilter
from ..models import CommissionEvent, SellerWallet
from .serializers import CommissionEventSerializer, MyRateSerializer, SellerWalletSerializer


class MyWalletView(APIView):
    permission_classes = [IsActiveVerifiedSellerActor]

    def get(self, request):
        wallet, _ = SellerWallet.objects.get_or_create(seller_id=request.user.id)
        return Response(SellerWalletSerializer(wallet).data)


class MyCommissionEventViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """`GET /seller/commission-events/` — my own ledger, cursor-paginated."""

    permission_classes = [IsActiveVerifiedSellerActor]
    serializer_class = CommissionEventSerializer
    pagination_class = DefaultCursorPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = CommissionEventFilter
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        return CommissionEvent.objects.filter(seller_id=self.request.user.id)


class MyRateView(APIView):
    permission_classes = [IsActiveVerifiedSellerActor]

    def get(self, request):
        return Response(MyRateSerializer(MyRateSerializer.for_seller(request.user.id), many=True).data)
