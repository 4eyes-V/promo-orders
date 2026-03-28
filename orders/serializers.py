from rest_framework import serializers


class OrderItemInputSerializer(serializers.Serializer):
    good_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)


class CreateOrderSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    goods = OrderItemInputSerializer(many=True)
    promo_code = serializers.CharField(required=False, allow_blank=False)

    def validate_goods(self, value):
        if not value:
            raise serializers.ValidationError('Goods list cannot be empty.')

        good_ids = [item['good_id'] for item in value]
        if len(good_ids) != len(set(good_ids)):
            raise serializers.ValidationError('Duplicate goods are not allowed.')

        return value


class OrderItemResponseSerializer(serializers.Serializer):
    good_id = serializers.IntegerField()
    quantity = serializers.IntegerField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    discount = serializers.DecimalField(max_digits=10, decimal_places=2)
    total = serializers.DecimalField(max_digits=10, decimal_places=2)


class OrderResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    user_id = serializers.IntegerField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    discount = serializers.DecimalField(max_digits=10, decimal_places=2)
    total = serializers.DecimalField(max_digits=10, decimal_places=2)
    goods = OrderItemResponseSerializer(many=True)