"""Commerce business logic kept out of views (service layer pattern)."""
from __future__ import annotations

import uuid
from decimal import Decimal

from django.db import transaction

from src.analytics.models import Event

from .models import Cart, CartItem, Order, OrderItem, Payment, Product


class OutOfStockError(Exception):
    """Raised when requested quantity exceeds available stock."""


class CartService:
    def __init__(self, user):
        self.user = user
        self.cart, _ = Cart.objects.get_or_create(customer=user)

    def add(self, product: Product, quantity: int = 1) -> CartItem:
        if quantity < 1:
            raise ValueError("Quantity must be positive")
        if product.stock < quantity:
            raise OutOfStockError(f"Only {product.stock} units of {product.sku} left")
        item, created = CartItem.objects.get_or_create(
            cart=self.cart, product=product, defaults={"quantity": quantity}
        )
        if not created:
            item.quantity += quantity
            item.save(update_fields=["quantity", "updated_at"])
        Event.log("cart_add", user=self.user, sku=product.sku, quantity=quantity)
        return item

    def remove(self, item_id) -> None:
        CartItem.objects.filter(cart=self.cart, id=item_id).delete()

    def clear(self) -> None:
        self.cart.items.all().delete()


class OrderService:
    """Creates orders atomically and decrements stock."""

    @staticmethod
    def reference() -> str:
        return f"ORD-{uuid.uuid4().hex[:10].upper()}"

    @transaction.atomic
    def checkout(self, user, shipping_address: str = "") -> Order:
        cart = Cart.objects.select_for_update().get(customer=user)
        lines = list(cart.items.select_related("product"))
        if not lines:
            raise ValueError("Cart is empty")
        order = Order.objects.create(
            reference=self.reference(), customer=user, shipping_address=shipping_address
        )
        for line in lines:
            product = Product.objects.select_for_update().get(pk=line.product_id)
            if product.stock < line.quantity:
                raise OutOfStockError(f"{product.sku} is out of stock")
            product.stock -= line.quantity
            product.save(update_fields=["stock", "updated_at"])
            OrderItem.objects.create(
                order=order, product=product, quantity=line.quantity, unit_price=product.price
            )
        order.recalculate()
        cart.items.all().delete()
        Event.log("order_created", user=user, reference=order.reference,
                  amount=float(order.total_amount))
        return order

    @transaction.atomic
    def pay(self, order: Order, provider: str = Payment.Provider.MOCK) -> Payment:
        payment, _ = Payment.objects.update_or_create(
            order=order,
            defaults={
                "provider": provider,
                "amount": order.total_amount or Decimal("0.00"),
                "is_successful": True,
                "provider_reference": f"pay_{uuid.uuid4().hex[:12]}",
            },
        )
        order.status = Order.Status.PAID
        order.save(update_fields=["status", "updated_at"])
        Event.log("order_paid", user=order.customer, reference=order.reference,
                  amount=float(order.total_amount))
        return payment
