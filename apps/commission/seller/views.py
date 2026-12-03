"""
The logged-in seller's own commission: their wallet balance, their own
ledger (cursor-paginated), and the rate that actually applies to them per
catalog type. Read-only everywhere — a seller never creates a Withdrawal or
CommissionPayment themselves; an admin does, against their events (see
apps.commission.admin_api)."""

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.permissions import IsActiveVerifiedSellerActor
from apps.core.pagination import DefaultCursorPagination
from config.storage import save_upload

from ..filters import CommissionEventFilter
from ..models import CommissionEvent, PayoutRequest, SellerWallet
from .serializers import (
    CommissionEventSerializer,
    MyRateSerializer,
    PayoutRequestCreateSerializer,
    PayoutRequestSerializer,
    SellerWalletSerializer,
)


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


class MyPayoutRequestViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    """`GET /seller/payout-requests/` — my own requests, cursor-paginated.
    `POST /seller/payout-requests/` (multipart) — ask for a payout of up to
    my `platform_due`, with an optional `attachment` (proof: bank details,
    an ID, whatever the seller wants to attach)."""

    permission_classes = [IsActiveVerifiedSellerActor]
    serializer_class = PayoutRequestSerializer
    pagination_class = DefaultCursorPagination
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        return PayoutRequest.objects.filter(seller_id=self.request.user.id)

    def create(self, request, *args, **kwargs):
        serializer = PayoutRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        wallet, _ = SellerWallet.objects.get_or_create(seller_id=request.user.id)
        if d["amount"] > wallet.platform_due:
            raise ValidationError({"amount": [f"Can't request more than what's due to you ({wallet.platform_due})."]})

        attachment_path = attachment_url = None
        upload = request.FILES.get("attachment")
        if upload is not None:
            attachment_path, attachment_url = save_upload(upload, "commission")

        row = PayoutRequest.objects.create(
            seller_id=request.user.id, amount=d["amount"], notes=d.get("notes"),
            attachment_path=attachment_path, attachment_url=attachment_url,
            created_by=request.user.id, creator_type=request.user.actor_type, creator_name=request.user.name,
        )
        return Response(PayoutRequestSerializer(row).data, status=201)


class MyRateView(APIView):
    permission_classes = [IsActiveVerifiedSellerActor]

    def get(self, request):
        return Response(MyRateSerializer(MyRateSerializer.for_seller(request.user.id), many=True).data)
