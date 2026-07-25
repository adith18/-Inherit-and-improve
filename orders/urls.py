from django.urls import path

from .views import OrderListView, PlaceOrderView

urlpatterns = [
    path('orders/', OrderListView.as_view(), name='order-list'),
    path('orders/place/', PlaceOrderView.as_view(), name='order-place'),
]
