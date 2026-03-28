from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from .models import User, Good, PromoCode, Order, OrderItem, PromoCodeUsage


class OrderCreationError(Exception):
    """Base exception for order creation errors."""


class PromoCodeError(OrderCreationError):
    """Raised when promo code is invalid."""


class UserNotFoundError(OrderCreationError):
    """Raised when user does not exist."""


class GoodNotFoundError(OrderCreationError):
    """Raised when one or more goods do not exist."""


def create_order(user_id: int, goods_payload: list[dict], promo_code_str: str | None = None) -> Order:
    with transaction.atomic():
        user = _get_user(user_id)
        goods_map = _get_goods_map(goods_payload)

        promo_code = None
        if promo_code_str:
            promo_code = _get_and_validate_promo_code(
                promo_code_str=promo_code_str,
                user=user,
            )

        items_data, order_price, order_discount, order_total, promo_applied = _build_order_items_data(
            goods_payload=goods_payload,
            goods_map=goods_map,
            promo_code=promo_code,
        )

        if promo_code_str and not promo_applied:
            raise PromoCodeError('Promo code is not applicable to any goods in the order.')

        order = Order.objects.create(
            user=user,
            promo_code=promo_code if promo_applied else None,
            price=order_price,
            discount=order_discount,
            total=order_total,
        )

        order_items = [
            OrderItem(
                order=order,
                good=item['good'],
                quantity=item['quantity'],
                price=item['price'],
                discount=item['discount'],
                total=item['total'],
            )
            for item in items_data
        ]
        OrderItem.objects.bulk_create(order_items)

        if promo_applied and promo_code:
            PromoCodeUsage.objects.create(
                user=user,
                promo_code=promo_code,
                order=order,
            )
            promo_code.used_count += 1
            promo_code.save(update_fields=['used_count'])

        return order


def _get_user(user_id: int) -> User:
    try:
        return User.objects.get(pk=user_id)
    except User.DoesNotExist as exc:
        raise UserNotFoundError('User does not exist.') from exc


def _get_goods_map(goods_payload: list[dict]) -> dict[int, Good]:
    good_ids = [item['good_id'] for item in goods_payload]
    goods = Good.objects.filter(id__in=good_ids).select_related('category')
    goods_map = {good.id: good for good in goods}

    if len(goods_map) != len(set(good_ids)):
        raise GoodNotFoundError('One or more goods do not exist.')

    return goods_map


def _get_and_validate_promo_code(promo_code_str: str, user: User) -> PromoCode:
    try:
        promo_code = PromoCode.objects.select_for_update().get(code=promo_code_str)
    except PromoCode.DoesNotExist as exc:
        raise PromoCodeError('Promo code does not exist.') from exc

    if promo_code.expires_at <= timezone.now():
        raise PromoCodeError('Promo code has expired.')

    if promo_code.used_count >= promo_code.max_usages:
        raise PromoCodeError('Promo code usage limit has been reached.')

    if PromoCodeUsage.objects.filter(user=user, promo_code=promo_code).exists():
        raise PromoCodeError('User has already used this promo code.')

    return promo_code


def _build_order_items_data(
    goods_payload: list[dict],
    goods_map: dict[int, Good],
    promo_code: PromoCode | None,
) -> tuple[list[dict], Decimal, Decimal, Decimal, bool]:
    items_data = []
    order_price = Decimal('0.00')
    order_discount = Decimal('0.00')
    order_total = Decimal('0.00')
    promo_applied = False

    for item in goods_payload:
        good = goods_map[item['good_id']]
        quantity = item['quantity']

        line_price = good.price * quantity
        line_discount = Decimal('0.00')

        if promo_code and _is_promo_applicable_to_good(promo_code, good):
            line_discount = (line_price * promo_code.discount).quantize(Decimal('0.01'))
            promo_applied = True

        line_total = line_price - line_discount

        items_data.append(
            {
                'good': good,
                'quantity': quantity,
                'price': line_price,
                'discount': line_discount,
                'total': line_total,
            }
        )

        order_price += line_price
        order_discount += line_discount
        order_total += line_total

    return items_data, order_price, order_discount, order_total, promo_applied


def _is_promo_applicable_to_good(promo_code: PromoCode, good: Good) -> bool:
    if good.is_excluded_from_promos:
        return False

    if promo_code.category and good.category_id != promo_code.category_id:
        return False

    return True