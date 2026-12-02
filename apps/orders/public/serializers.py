from rest_framework import serializers

from ..models import PaymentGateway


class PublicPaymentGatewaySerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentGateway
        fields = ["id", "name", "name_bn", "slug", "description", "description_bn", "icon_url"]
