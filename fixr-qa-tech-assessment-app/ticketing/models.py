from django.db import models


class Event(models.Model):
    name = models.CharField(max_length=200)

    def __str__(self) -> str:
        return self.name


class Seat(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        HELD = "held", "Held"
        SOLD = "sold", "Sold"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="seats")
    label = models.CharField(max_length=16)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.AVAILABLE
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "label"], name="uniq_seat_label_per_event"
            )
        ]
        indexes = [models.Index(fields=["event", "status"])]
        ordering = ["id"]

    def __str__(self) -> str:
        return f"{self.label} ({self.status})"


class Order(models.Model):
    class Status(models.TextChoices):
        HELD = "held", "Held"
        PAID = "paid", "Paid"
        RELEASED = "released", "Released"
        EXPIRED = "expired", "Expired"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="orders")
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.HELD
    )
    hold_expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    idempotency_key = models.CharField(
        max_length=255, null=True, blank=True, unique=True
    )
    payment_token = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return f"Order #{self.pk} ({self.status})"


class OrderSeat(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="order_seats")
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE, related_name="order_seats")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["order", "seat"], name="uniq_order_seat")
        ]
