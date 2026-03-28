from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import CreateOrderSerializer, OrderResponseSerializer
from .services import (
    create_order,
    GoodNotFoundError,
    PromoCodeError,
    UserNotFoundError,
)


class OrderCreateAPIView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        try:
            order = create_order(
                user_id=validated_data['user_id'],
                goods_payload=validated_data['goods'],
                promo_code_str=validated_data.get('promo_code'),
            )
        except (UserNotFoundError, GoodNotFoundError, PromoCodeError) as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response_data = {
            'id': order.id,
            'user_id': order.user_id,
            'price': order.price,
            'discount': order.discount,
            'total': order.total,
            'goods': [
                {
                    'good_id': item.good_id,
                    'quantity': item.quantity,
                    'price': item.price,
                    'discount': item.discount,
                    'total': item.total,
                }
                for item in order.items.all()
            ],
        }

        response_serializer = OrderResponseSerializer(response_data)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)