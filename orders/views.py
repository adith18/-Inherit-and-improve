"""
Thin API views. This is the entire fix for "frontend makes direct
database calls": the client only ever talks to these authenticated
endpoints over HTTP -- it never receives DB credentials and never
executes a query directly. Every view here does exactly three things:
parse/validate the request shape, call one function in the service
layer, and shape the response. No business logic lives here.
"""

from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import InventoryError, OrderValidationError
from .models import Order
from .serializers import OrderSerializer, PlaceOrderInputSerializer
from .services import place_order


class OrderListView(generics.ListAPIView):
    """Authenticated users can only ever see their own orders."""
    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related('items__product')


class PlaceOrderView(APIView):
    def post(self, request):
        input_serializer = PlaceOrderInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        try:
            order = place_order(
                user=request.user,
                items=data['items'],
                coupon_code=data.get('coupon_code'),
            )
        except OrderValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except InventoryError as e:
            return Response({'error': str(e)}, status=status.HTTP_409_CONFLICT)

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
