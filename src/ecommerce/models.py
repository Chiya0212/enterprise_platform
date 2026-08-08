"""E-commerce domain: catalog, cart, orders, payments."""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify

from src.core.models import SoftDeleteModel, TimeStampedModel


class Category(SoftDeleteModel):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)

    class Meta(SoftDeleteModel.Meta):
        verbose_name_plural = "categories"
        ordering = ("name",)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class ProductQuerySet(models.QuerySet):
    def alive(self):
        return self.filter(is_deleted=False)

    def in_stock(self):
        return self.alive().filter(stock__gt=0)

    def search(self, term: str):
        if not term:
            return self.alive()
        return self.alive().filter(models.Q(name__icontains=term) | models.Q(sku__icontains=term))


class Product(SoftDeleteModel):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    sku = models.CharField(max_length=40, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2,
                                validators=[MinValueValidator(Decimal("0.01"))])
    stock = models.PositiveIntegerField(default=0)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("4.50"))
    is_featured = models.BooleanField(default=False)

    objects = ProductQuerySet.as_manager()

    class Meta(SoftDeleteModel.Meta):
        indexes = [models.Index(fields=["sku"]), models.Index(fields=["is_featured"])]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.name}-{self.sku}")
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} [{self.sku}]"

    @property
    def in_stock(self) -> bool:
        return self.stock > 0


class Cart(TimeStampedModel):
    customer = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                    related_name="cart")

    @property
    def subtotal(self) -> Decimal:
        return sum((line.line_total for line in self.items.all()), Decimal("0.00"))

    @property
    def item_count(self) -> int:
        return sum(line.quantity for line in self.items.all())

    def __str__(self) -> str:
        return f"Cart<{self.customer_id}>"


class CartItem(TimeStampedModel):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta(TimeStampedModel.Meta):
        constraints = [models.UniqueConstraint(fields=["cart", "product"], name="uniq_cart_product")]

    @property
    def line_total(self) -> Decimal:
        return self.product.price * self.quantity


class OrderQuerySet(models.QuerySet):
    def paid(self):
        return self.filter(status__in=[Order.Status.PAID, Order.Status.SHIPPED,
                                       Order.Status.DELIVERED])


class Order(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending payment"
        PAID = "paid", "Paid"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"
        REFUNDED = "refunded", "Refunded"

    reference = models.CharField(max_length=24, unique=True)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 related_name="orders")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING,
                              db_index=True)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    shipping_address = models.TextField(blank=True)

    objects = OrderQuerySet.as_manager()

    def __str__(self) -> str:
        return self.reference

    def recalculate(self) -> Decimal:
        self.total_amount = sum((i.line_total for i in self.items.all()), Decimal("0.00"))
        self.save(update_fields=["total_amount", "updated_at"])
        return self.total_amount


class OrderItem(TimeStampedModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity


class Payment(TimeStampedModel):
    class Provider(models.TextChoices):
        STRIPE = "stripe", "Stripe"
        RAZORPAY = "razorpay", "Razorpay"
        MOCK = "mock", "Sandbox"

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="payment")
    provider = models.CharField(max_length=12, choices=Provider.choices, default=Provider.MOCK)
    provider_reference = models.CharField(max_length=80, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    is_successful = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"{self.provider}:{self.order.reference}"
