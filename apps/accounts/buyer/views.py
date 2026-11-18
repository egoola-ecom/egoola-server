"""
The buyer's own account endpoints (`/api/v1/buyer/me/...`): profile, avatar,
and password. Every buyer who can log in at all can use every endpoint here
(`IsBuyerActor`) — unlike a seller, a buyer has no "locked but can still log
in" state (see `User.LOGIN_STATUSES`): suspended means no token, not a
reduced one.
"""

from django.contrib.auth.hashers import make_password
from django.db import transaction
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.permissions import IsBuyerActor
from apps.core.models import ActorType
from config.storage import delete_upload, save_upload

from ..models import User
from .serializers import BuyerAvatarUploadSerializer, BuyerChangePasswordSerializer, BuyerSelfSerializer


def _own_profile(buyer_id):
    return User.objects.select_related("country", "state", "city", "thana").get(pk=buyer_id)


class BuyerMeView(APIView):
    """`GET` the buyer's own profile; `PATCH` to edit it (JSON body)."""

    permission_classes = [IsBuyerActor]

    def get(self, request):
        return Response(BuyerSelfSerializer(_own_profile(request.user.pk)).data)

    def patch(self, request):
        buyer = _own_profile(request.user.pk)
        serializer = BuyerSelfSerializer(buyer, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            serializer.save(updated_by=buyer.pk, updater_type=ActorType.USER, updater_name=buyer.name)
        return Response(BuyerSelfSerializer(_own_profile(buyer.pk)).data)


class BuyerAvatarView(APIView):
    """`POST`/`PUT` a multipart `image` to set or replace the buyer's own
    avatar; the old file is deleted. `DELETE` clears it back to empty."""

    permission_classes = [IsBuyerActor]

    def post(self, request):
        buyer = _own_profile(request.user.pk)
        serializer = BuyerAvatarUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        old_path = buyer.profile_pic_path
        path, url = save_upload(serializer.validated_data["image"], "profile-pics", "buyer")
        buyer.profile_pic_path = path
        buyer.profile_pic_url = url
        buyer.updated_by, buyer.updater_type, buyer.updater_name = buyer.pk, ActorType.USER, buyer.name
        buyer.save(update_fields=["profile_pic_path", "profile_pic_url", "updated_by", "updater_type", "updater_name"])
        if old_path and old_path != path:
            delete_upload(old_path)
        return Response(BuyerSelfSerializer(_own_profile(buyer.pk)).data)

    put = post

    def delete(self, request):
        buyer = _own_profile(request.user.pk)
        old_path = buyer.profile_pic_path
        buyer.profile_pic_path = None
        buyer.profile_pic_url = None
        buyer.updated_by, buyer.updater_type, buyer.updater_name = buyer.pk, ActorType.USER, buyer.name
        buyer.save(update_fields=["profile_pic_path", "profile_pic_url", "updated_by", "updater_type", "updater_name"])
        if old_path:
            delete_upload(old_path)
        return Response(BuyerSelfSerializer(_own_profile(buyer.pk)).data)


class BuyerChangePasswordView(APIView):
    """The buyer changes their own password; the current one is required."""

    permission_classes = [IsBuyerActor]

    def post(self, request):
        buyer = _own_profile(request.user.pk)
        serializer = BuyerChangePasswordSerializer(data=request.data, context={"buyer": buyer})
        serializer.is_valid(raise_exception=True)
        buyer.password = make_password(serializer.validated_data["new_password"])
        buyer.updated_by, buyer.updater_type, buyer.updater_name = buyer.pk, ActorType.USER, buyer.name
        buyer.save(update_fields=["password", "updated_by", "updater_type", "updater_name"])
        return Response({"detail": "Password changed."})
