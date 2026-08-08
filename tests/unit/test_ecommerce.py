from decimal import Decimal

import pytest

from src.ecommerce.models import Order, Product
from src.ecommerce.services import CartService, OrderService, OutOfStockError


@pytest.mark.django_db
def test_product_slug_and_stock_flag(product):
    assert product.slug.startswith("edge-node")
    assert product.in_stock
    product.stock = 0
    assert not product.in_stock


@pytest.mark.django_db
def test_queryset_helpers(product, category):
    Product.objects.create(category=category, name="Dead", sku="SKU-2",
                           price=Decimal("5.00"), stock=0, is_deleted=True)
    assert Product.objects.alive().count() == 1
    assert Product.objects.in_stock().count() == 1
    assert Product.objects.search("edge").count() == 1
    assert Product.objects.search("").count() == 1


@pytest.mark.django_db
def test_soft_delete(product):
    product.soft_delete()
    assert Product.objects.alive().count() == 0


@pytest.mark.django_db
def test_cart_add_merges_quantity(user, product):
    service = CartService(user)
    service.add(product, 2)
    item = service.add(product, 3)
    assert item.quantity == 5
    assert service.cart.item_count == 5
    assert service.cart.subtotal == product.price * 5


@pytest.mark.django_db
def test_cart_rejects_bad_quantity_and_overselling(user, product):
    service = CartService(user)
    with pytest.raises(ValueError):
        service.add(product, 0)
    with pytest.raises(OutOfStockError):
        service.add(product, product.stock + 1)


@pytest.mark.django_db
def test_cart_remove_and_clear(user, product):
    service = CartService(user)
    item = service.add(product, 1)
    service.remove(item.id)
    assert service.cart.items.count() == 0
    service.add(product, 1)
    service.clear()
    assert service.cart.items.count() == 0


@pytest.mark.django_db
def test_checkout_creates_order_and_decrements_stock(user, product):
    CartService(user).add(product, 3)
    order = OrderService().checkout(user, "1 Enterprise Way")
    product.refresh_from_db()
    assert product.stock == 22
    assert order.total_amount == product.price * 3
    assert order.items.count() == 1
    assert order.customer == user


@pytest.mark.django_db
def test_checkout_empty_cart_raises(user):
    CartService(user)
    with pytest.raises(ValueError):
        OrderService().checkout(user)


@pytest.mark.django_db
def test_payment_marks_order_paid(user, product):
    CartService(user).add(product, 1)
    service = OrderService()
    order = service.checkout(user)
    payment = service.pay(order)
    order.refresh_from_db()
    assert payment.is_successful
    assert order.status == Order.Status.PAID
    assert Order.objects.paid().count() == 1
