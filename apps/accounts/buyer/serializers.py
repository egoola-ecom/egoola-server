"""
Serializers for the buyer's own endpoints (`/api/v1/buyer/me/...`). See
buyer/views.py.
"""

from django.contrib.auth.hashers import check_password
from django.contrib.auth.password_validation import validate_password as run_password_validators
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.core.location import LocationConsistencyMixin

from ..models import User


class BuyerSelfSerializer(LocationConsistencyMixin, serializers.ModelSerializer):
    """A buyer's own profile (`/buyer/me/`) — what they may read and edit.

    Editable: name, description, address line, location (country/state/
    city/thana, one branch of the geography tree) and the free-form
    skills/experiences/interests/educations. Not editable here: phone and
    email (both are login identifiers — sending a different value is a
    400), the avatar (see `/buyer/me/avatar/`), status and wallet."""

    class Meta:
        model = User
        fields = [
            "id", "name", "email", "phone",
            "profile_pic_url", "description", "address_line",
            "country", "state", "city", "thana",
            "skills", "experiences", "interests", "educations",
            "email_verified_at", "phone_verified_at",
            "wallet_balance", "status", "created_at",
        ]
        read_only_fields = [
            "profile_pic_url", "email_verified_at", "phone_verified_at",
            "wallet_balance", "status", "created_at",
        ]
        extra_kwargs = {
            "description": {"allow_blank": True},
            "address_line": {"allow_blank": True},
        }

    def validate_phone(self, value):
        if value != self.instance.phone:
            raise serializers.ValidationError("Phone cannot be changed.")
        return value

    def validate_email(self, value):
        # Email, like phone, is a login identifier — locked the same way,
        # not just checked for uniqueness (the empty-string-means-None
        # normalizing done at sign-up doesn't matter here either, since
        # any change at all is rejected).
        normalized = value if value not in (None, "") else None
        if normalized != self.instance.email:
            raise serializers.ValidationError("Email cannot be changed.")
        return normalized


class BuyerAvatarUploadSerializer(serializers.Serializer):
    image = serializers.ImageField()


class BuyerChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, style={"input_type": "password"})
    new_password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate_current_password(self, value):
        if not check_password(value, self.context["buyer"].password):
            raise serializers.ValidationError("Incorrect password.")
        return value

    def validate_new_password(self, value):
        try:
            run_password_validators(value, self.context["buyer"])
        except DjangoValidationError as error:
            raise serializers.ValidationError(list(error.messages))
        return value

    def validate(self, attrs):
        if attrs["new_password"] == attrs["current_password"]:
            raise serializers.ValidationError(
                {"new_password": "The new password must be different from the current one."}
            )
        return attrs
