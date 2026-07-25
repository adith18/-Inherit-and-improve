from rest_framework import serializers

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = OrderItem
        fields = ['product', 'product_name', 'quantity', 'unit_price']
        read_only_fields = ['unit_price']


class OrderSerializer(serializers.ModelSerializer):
    """Read serializer -- what the client gets back."""
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ['id', 'total', 'status', 'coupon_code', 'created_at', 'items']
        read_only_fields = fields


class PlaceOrderItemInputSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)


class PlaceOrderInputSerializer(serializers.Serializer):
    """
    Write serializer -- this is the ONLY validation of request shape.
    Business rules (stock, coupon validity, pricing) still live in
    orders.services, not here -- this just checks the request is
    well-formed before it's handed to the service layer.
    """
    items = PlaceOrderItemInputSerializer(many=True)
    coupon_code = serializers.CharField(required=False, allow_blank=True, max_length=32)
