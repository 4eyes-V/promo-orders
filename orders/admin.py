from django.contrib import admin
from .models import (
    User,
    Category,
    Good,
    PromoCode,
    Order,
    OrderItem,
    PromoCodeUsage,
)

admin.site.register(User)
admin.site.register(Category)
admin.site.register(Good)
admin.site.register(PromoCode)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(PromoCodeUsage)