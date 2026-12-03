"""
Admin "Commission" surface: platform/seller rates (+ history), every
seller's wallet, the commission-event ledger, and the two batch actions —
Withdrawal (platform hands money to a seller) and CommissionPayment (a
seller hands commission to the platform). See apps.commission.services for
the business logic; every view here is a thin wrapper around it.
"""

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.permissions import IsAdminActor
from apps.core.pagination import DefaultCursorPagination
from config.storage import save_upload

from .. import services
from ..filters import CommissionEventFilter, PayoutRequestFilter, SellerWalletFilter
from ..models import (
    CommissionEvent,
    CommissionPayment,
    CommissionRateHistory,
    PayoutRequest,
    PayoutRequestStatus,
    SellerCommissionRate,
    SellerWallet,
    Withdrawal,
)
from .serializers import (
    CommissionEventSerializer,
    CommissionPaymentCreateSerializer,
    CommissionPaymentSerializer,
    CommissionRateHistorySerializer,
    PayoutRequestApproveSerializer,
    PayoutRequestRejectSerializer,
    PayoutRequestSerializer,
    PlatformRateChangeSerializer,
    PlatformSettingSerializer,
    SellerCommissionRateSerializer,
    SellerRateChangeSerializer,
    SellerWalletSerializer,
    WithdrawalCreateSerializer,
    WithdrawalSerializer,
)


class PlatformSettingView(APIView):
    """`GET` the one platform-wide settings row. `PATCH {"changes": [...]}`
    — each item is one catalog type's new rate (see PlatformRateChangeSerializer);
    every change is journaled in CommissionRateHistory."""

    permission_classes = [IsAdminActor]

    def get(self, request):
        return Response(PlatformSettingSerializer(services.platform_settings()).data)

    def patch(self, request):
        changes = request.data.get("changes")
        window = request.data.get("return_window_days")
        if not changes and window is None:
            raise ValidationError({"changes": ["Provide at least one rate change, or return_window_days."]})
        for raw in changes or []:
            serializer = PlatformRateChangeSerializer(data=raw)
            serializer.is_valid(raise_exception=True)
            d = serializer.validated_data
            services.set_platform_rate(
                d["catalog_type"], d["rate_type"], d["rate_value"], d.get("cap_amount"),
                request.user, d.get("note"),
            )
        if window is not None:
            row = services.platform_settings()
            row.return_window_days = window
            row.updated_by, row.updater_type, row.updater_name = request.user.id, request.user.actor_type, request.user.name
            row.save(update_fields=["return_window_days", "updated_by", "updater_type", "updater_name", "updated_at"])
        return Response(PlatformSettingSerializer(services.platform_settings()).data)


class SellerCommissionRateViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """`GET /commission/rates/?seller=` — every seller's own-rate override.
    `POST /commission/rates/` — create or change one (upsert on
    seller+catalog_type); see SellerRateChangeSerializer."""

    permission_classes = [IsAdminActor]
    serializer_class = SellerCommissionRateSerializer
    queryset = SellerCommissionRate.objects.select_related("seller").order_by("-updated_at")
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["seller", "catalog_type"]

    def create(self, request, *args, **kwargs):
        serializer = SellerRateChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            row = services.set_seller_rate(
                d["seller"], d["catalog_type"], d["rate_type"], d["rate_value"], d.get("cap_amount"),
                request.user, d.get("note"),
            )
        except ValueError as exc:
            raise ValidationError(str(exc))
        return Response(SellerCommissionRateSerializer(row).data, status=status.HTTP_201_CREATED)


class CommissionRateHistoryListView(ListAPIView):
    permission_classes = [IsAdminActor]
    serializer_class = CommissionRateHistorySerializer
    pagination_class = DefaultCursorPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["scope", "seller", "catalog_type"]
    ordering = ["-created_at", "-id"]
    queryset = CommissionRateHistory.objects.select_related("seller")


class SellerWalletViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """`GET /commission/wallets/` (cursor-paginated, `search` by seller
    name/email/phone) and `GET /commission/wallets/{seller_id}/` — looked up
    by seller id, not wallet id, since that's what every other admin screen
    links by."""

    permission_classes = [IsAdminActor]
    serializer_class = SellerWalletSerializer
    pagination_class = DefaultCursorPagination
    lookup_field = "seller_id"
    lookup_url_kwarg = "seller_id"
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = SellerWalletFilter
    search_fields = ["seller__name", "seller__email", "seller__phone"]
    ordering_fields = ["updated_at", "due_to_platform", "platform_due"]
    ordering = ["-updated_at"]
    queryset = SellerWallet.objects.select_related("seller")


class CommissionEventViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """`GET /commission/events/` (cursor-paginated) — the ledger. See
    CommissionEventFilter for `selectable=true`, the filter a Withdrawal/
    CommissionPayment screen uses to only show what it can actually include."""

    permission_classes = [IsAdminActor]
    serializer_class = CommissionEventSerializer
    pagination_class = DefaultCursorPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = CommissionEventFilter
    ordering_fields = ["created_at", "eligible_at"]
    ordering = ["-created_at", "-id"]
    queryset = CommissionEvent.objects.select_related("seller")


class PayoutRequestViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """`GET /commission/payout-requests/?status=pending` — a seller's own
    ask for a payout. `POST .../{id}/approve/` picks the actual `paid_out`
    CommissionEvents to cover it and creates the Withdrawal (see
    services.create_withdrawal); `POST .../{id}/reject/` just records why."""

    permission_classes = [IsAdminActor]
    serializer_class = PayoutRequestSerializer
    pagination_class = DefaultCursorPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = PayoutRequestFilter
    ordering = ["-created_at", "-id"]
    queryset = PayoutRequest.objects.select_related("seller")

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        payout_request = self.get_object()
        if payout_request.status != PayoutRequestStatus.PENDING:
            raise ValidationError(f"Already {payout_request.status}.")
        serializer = PayoutRequestApproveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            withdrawal = services.create_withdrawal(
                payout_request.seller_id, d["commission_events"], request.user,
                notes=d.get("notes") or payout_request.notes,
            )
        except ValueError as exc:
            raise ValidationError(str(exc))

        payout_request.status = PayoutRequestStatus.APPROVED
        payout_request.withdrawal = withdrawal
        payout_request.updated_by, payout_request.updater_type, payout_request.updater_name = (
            request.user.id, request.user.actor_type, request.user.name,
        )
        payout_request.save(update_fields=["status", "withdrawal", "updated_by", "updater_type", "updater_name", "updated_at"])
        return Response(PayoutRequestSerializer(payout_request).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        payout_request = self.get_object()
        if payout_request.status != PayoutRequestStatus.PENDING:
            raise ValidationError(f"Already {payout_request.status}.")
        serializer = PayoutRequestRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        payout_request.status = PayoutRequestStatus.REJECTED
        payout_request.decision_note = serializer.validated_data.get("decision_note")
        payout_request.updated_by, payout_request.updater_type, payout_request.updater_name = (
            request.user.id, request.user.actor_type, request.user.name,
        )
        payout_request.save(update_fields=[
            "status", "decision_note", "updated_by", "updater_type", "updater_name", "updated_at",
        ])
        return Response(PayoutRequestSerializer(payout_request).data)


class _BatchCreateView(APIView):
    """Shared shape: validate, optionally store one attachment, call the
    service, return the created row. Subclasses set `create_serializer`,
    `out_serializer` and `service_fn`."""

    permission_classes = [IsAdminActor]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    create_serializer = None
    out_serializer = None

    def service_fn(self, seller_id, event_ids, actor, **kwargs):
        raise NotImplementedError

    def post(self, request):
        serializer = self.create_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        attachment_path = attachment_url = None
        upload = request.FILES.get("attachment")
        if upload is not None:
            attachment_path, attachment_url = save_upload(upload, "commission")

        try:
            row = self.service_fn(
                d["seller"], d["commission_events"], request.user,
                notes=d.get("notes"), meta_data=d.get("meta_data"),
                attachment_path=attachment_path, attachment_url=attachment_url,
            )
        except ValueError as exc:
            raise ValidationError(str(exc))
        return Response(self.out_serializer(row).data, status=status.HTTP_201_CREATED)


class WithdrawalViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAdminActor]
    serializer_class = WithdrawalSerializer
    pagination_class = DefaultCursorPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["seller"]
    ordering = ["-created_at", "-id"]
    queryset = Withdrawal.objects.select_related("seller").prefetch_related("event_links")


class WithdrawalCreateView(_BatchCreateView):
    create_serializer = WithdrawalCreateSerializer
    out_serializer = WithdrawalSerializer

    def service_fn(self, seller_id, event_ids, actor, **kwargs):
        return services.create_withdrawal(seller_id, event_ids, actor, **kwargs)


class CommissionPaymentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAdminActor]
    serializer_class = CommissionPaymentSerializer
    pagination_class = DefaultCursorPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["seller"]
    ordering = ["-created_at", "-id"]
    queryset = CommissionPayment.objects.select_related("seller").prefetch_related("event_links")


class CommissionPaymentCreateView(_BatchCreateView):
    create_serializer = CommissionPaymentCreateSerializer
    out_serializer = CommissionPaymentSerializer

    def service_fn(self, seller_id, event_ids, actor, **kwargs):
        return services.create_commission_payment(seller_id, event_ids, actor, **kwargs)
