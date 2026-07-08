"""DRF views: I/O only. Each view parses input, calls a service, serializes the
result, and chooses a status code. Domain exceptions raised by services are
turned into HTTP by ticketing.error_handling.domain_exception_handler.

@extend_schema decorators document the contract for the OpenAPI schema / Swagger
UI; they carry no business logic."""
from django.conf import settings
from django.http import Http404
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiTypes,
    extend_schema,
    inline_serializer,
)
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from ticketing.exceptions import EventNotFoundError, OrderNotFoundError
from ticketing.models import Event, Order, Seat
from ticketing.serializers import (
    CheckoutSerializer,
    CreateOrderSerializer,
    ExpireHoldsSerializer,
    OrderSerializer,
    SeatSerializer,
)
from ticketing.services import checkout as checkout_service
from ticketing.services import expiry as expiry_service
from ticketing.services import holds as holds_service
from ticketing.services.seed import reset_and_seed

ErrorSerializer = inline_serializer(
    name="Error",
    fields={
        "error_code": serializers.CharField(),
        "detail": serializers.CharField(),
    },
)


def _get_order_or_404(order_id: int) -> Order:
    order = Order.objects.filter(pk=order_id).first()
    if order is None:
        raise OrderNotFoundError()
    return order


class SeatListView(APIView):
    @extend_schema(
        responses={200: SeatSerializer(many=True), 404: ErrorSerializer},
        summary="List seats for an event with their current status.",
    )
    def get(self, request, event_id: int):
        if not Event.objects.filter(pk=event_id).exists():
            raise EventNotFoundError()
        seats = Seat.objects.filter(event_id=event_id).order_by("id")
        return Response(SeatSerializer(seats, many=True).data)


class OrderCreateView(APIView):
    @extend_schema(
        request=CreateOrderSerializer,
        responses={201: OrderSerializer, 400: ErrorSerializer, 404: ErrorSerializer,
                   409: ErrorSerializer},
        summary="Place a hold on 1-6 seats for an event.",
    )
    def post(self, request):
        payload = CreateOrderSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        order = holds_service.create_hold(
            payload.validated_data["event_id"],
            payload.validated_data["seat_ids"],
        )
        return Response(
            OrderSerializer(order).data, status=status.HTTP_201_CREATED
        )


class OrderDetailView(APIView):
    @extend_schema(
        responses={200: OrderSerializer, 404: ErrorSerializer},
        summary="Retrieve an order's status, seats, and hold_expires_at.",
    )
    def get(self, request, order_id: int):
        order = _get_order_or_404(order_id)
        return Response(OrderSerializer(order).data)


class OrderReleaseView(APIView):
    @extend_schema(
        request=None,
        responses={200: OrderSerializer, 404: ErrorSerializer, 409: ErrorSerializer},
        summary="Release a held order, returning its seats to available.",
    )
    def post(self, request, order_id: int):
        order = holds_service.release_order(order_id)
        return Response(OrderSerializer(order).data)


class OrderCheckoutView(APIView):
    @extend_schema(
        request=CheckoutSerializer,
        parameters=[
            OpenApiParameter(
                name="Idempotency-Key",
                location=OpenApiParameter.HEADER,
                required=True,
                type=OpenApiTypes.STR,
                description="Idempotency key; replays the original result on retry.",
            )
        ],
        responses={
            200: OrderSerializer,
            400: ErrorSerializer,
            402: ErrorSerializer,
            404: ErrorSerializer,
            409: ErrorSerializer,
            504: ErrorSerializer,
        },
        summary="Resolve payment and sell the held seats (idempotent).",
    )
    def post(self, request, order_id: int):
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            return Response(
                {
                    "error_code": "missing_idempotency_key",
                    "detail": "The Idempotency-Key header is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        payload = CheckoutSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        order = checkout_service.checkout_order(
            order_id, idempotency_key, payload.validated_data["payment_token"]
        )
        return Response(OrderSerializer(order).data)


class ExpireHoldsView(APIView):
    @extend_schema(
        request=ExpireHoldsSerializer,
        responses={
            200: inline_serializer(
                name="ExpireHoldsResult",
                fields={"expired_count": serializers.IntegerField(required=False)},
            )
        },
        summary="[test] Force-expire a specific order, or sweep all due holds.",
    )
    def post(self, request):
        if not settings.TEST_ENDPOINTS_ENABLED:
            raise Http404()
        payload = ExpireHoldsSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        order_id = payload.validated_data.get("order_id")
        if order_id is not None:
            order = expiry_service.expire_order(order_id)
            return Response(OrderSerializer(order).data)
        expired = expiry_service.expire_due_holds()
        return Response({"expired_count": expired})


class ResetView(APIView):
    @extend_schema(
        request=None,
        responses={
            200: inline_serializer(
                name="ResetResult",
                fields={
                    "event_id": serializers.IntegerField(),
                    "held_order_id": serializers.IntegerField(),
                },
            )
        },
        summary="[test] Wipe and re-seed the demo state.",
    )
    def post(self, request):
        if not settings.TEST_ENDPOINTS_ENABLED:
            raise Http404()
        result = reset_and_seed()
        return Response(result)
