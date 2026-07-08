from rest_framework import serializers

from ticketing.models import Order, Seat


class SeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Seat
        fields = ["id", "label", "status"]


class OrderSerializer(serializers.ModelSerializer):
    seats = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "event",
            "status",
            "hold_expires_at",
            "created_at",
            "seats",
        ]

    def get_seats(self, order: Order) -> list[dict]:
        seats = Seat.objects.filter(order_seats__order=order).order_by("id")
        return SeatSerializer(seats, many=True).data


class CreateOrderSerializer(serializers.Serializer):
    event_id = serializers.IntegerField()
    seat_ids = serializers.ListField(
        child=serializers.IntegerField(), allow_empty=True
    )


class CheckoutSerializer(serializers.Serializer):
    payment_token = serializers.CharField()


class ExpireHoldsSerializer(serializers.Serializer):
    order_id = serializers.IntegerField(required=False)
