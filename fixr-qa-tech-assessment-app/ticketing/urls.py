from django.urls import path

from ticketing.views import (
    ExpireHoldsView,
    OrderCheckoutView,
    OrderCreateView,
    OrderDetailView,
    OrderReleaseView,
    ResetView,
    SeatListView,
)

urlpatterns = [
    path("events/<int:event_id>/seats/", SeatListView.as_view()),
    path("orders/", OrderCreateView.as_view()),
    path("orders/<int:order_id>/", OrderDetailView.as_view()),
    path("orders/<int:order_id>/release/", OrderReleaseView.as_view()),
    path("orders/<int:order_id>/checkout/", OrderCheckoutView.as_view()),
    path("test/expire-holds/", ExpireHoldsView.as_view()),
    path("test/reset/", ResetView.as_view()),
]
