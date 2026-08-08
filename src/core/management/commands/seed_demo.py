"""Populate the platform with realistic demo data for all five modules."""
import random
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from src.analytics.models import Event, KPISnapshot
from src.ecommerce.models import Category, Order, OrderItem, Payment, Product
from src.gateway.models import CircuitBreaker, Route, Service, UpstreamCall
from src.saas.models import Plan, Subscription, Tenant
from src.saas.services import TenantService

User = get_user_model()

CATEGORIES = ["Compute", "Devices", "Software", "Accessories", "Networking"]
SERVICES = [
    ("identity-service", "http://identity:8001", "/api/v1/auth"),
    ("commerce-service", "http://commerce:8002", "/api/v1/commerce"),
    ("tenancy-service", "http://tenancy:8003", "/api/v1/saas"),
    ("analytics-service", "http://analytics:8004", "/api/v1/analytics"),
]


class Command(BaseCommand):
    help = "Seed demo data (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--products", type=int, default=40)
        parser.add_argument("--orders", type=int, default=60)

    def handle(self, *args, **options):
        random.seed(42)
        admin = self._admin()
        customers = self._customers()
        products = self._catalog(options["products"])
        self._orders(customers, products, options["orders"])
        self._saas(admin, customers)
        self._gateway()
        self._kpis()
        self.stdout.write(self.style.SUCCESS("Demo data ready. Login: admin@platform.io / Admin#12345"))

    def _admin(self):
        admin = User.objects.filter(email="admin@platform.io").first()
        if not admin:
            admin = User.objects.create_superuser("admin@platform.io", "Admin#12345",
                                                  first_name="Platform", last_name="Admin")
        return admin

    def _customers(self):
        users = []
        for i in range(1, 9):
            email = f"user{i}@platform.io"
            user = User.objects.filter(email=email).first() or User.objects.create_user(
                email, "Demo#12345", first_name=f"User{i}", last_name="Demo",
                role=User.Role.CUSTOMER,
            )
            users.append(user)
        return users

    def _catalog(self, count):
        categories = [Category.objects.get_or_create(name=name)[0] for name in CATEGORIES]
        products = []
        for i in range(count):
            sku = f"SKU-{1000 + i}"
            product, _ = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": f"{random.choice(CATEGORIES)} Unit {i + 1}",
                    "category": random.choice(categories),
                    "price": Decimal(random.randrange(499, 89999)) / 100 * 10,
                    "stock": random.randint(5, 400),
                    "rating": Decimal(str(round(random.uniform(3.6, 5.0), 2))),
                    "is_featured": i % 7 == 0,
                    "description": "Enterprise-grade component with 24/7 support and SLA backing.",
                },
            )
            products.append(product)
        return products

    def _orders(self, customers, products, count):
        for _ in range(count):
            customer = random.choice(customers)
            order, created = Order.objects.get_or_create(
                reference=f"ORD-{random.randrange(10**9, 10**10)}",
                defaults={"customer": customer, "status": Order.Status.PAID},
            )
            if not created:
                continue
            for product in random.sample(products, k=min(3, len(products))):
                OrderItem.objects.create(order=order, product=product,
                                         quantity=random.randint(1, 4), unit_price=product.price)
                Event.log("product_view", user=customer, sku=product.sku)
            order.recalculate()
            Payment.objects.get_or_create(order=order, defaults={
                "amount": order.total_amount, "is_successful": True})
            Event.log("cart_add", user=customer)
            Event.log("order_created", user=customer, reference=order.reference)
            Event.log("order_paid", user=customer, amount=float(order.total_amount))

    def _saas(self, admin, customers):
        plans = [
            ("Free", Plan.Tier.FREE, 0, 3, 5_000, ["Community support"]),
            ("Starter", Plan.Tier.STARTER, 2900, 10, 50_000, ["Email support", "99.5% SLA"]),
            ("Growth", Plan.Tier.GROWTH, 9900, 50, 500_000, ["Priority support", "99.9% SLA", "SSO"]),
            ("Enterprise", Plan.Tier.ENTERPRISE, 49900, 500, 5_000_000,
             ["Dedicated CSM", "99.99% SLA", "SSO + SCIM", "Private cloud"]),
        ]
        plan_objects = []
        for name, tier, price, seats, quota, features in plans:
            plan, _ = Plan.objects.get_or_create(name=name, defaults={
                "tier": tier, "monthly_price": Decimal(price) / 100, "seat_limit": seats,
                "api_quota_per_day": quota, "features": features})
            plan_objects.append(plan)
        service = TenantService()
        for index, name in enumerate(["Acme Corp", "Globex", "Initech", "Umbrella Labs"]):
            if Tenant.objects.filter(name=name).exists():
                continue
            tenant = service.provision(admin, name, plan_objects[index % len(plan_objects)])
            for user in customers[: index + 2]:
                try:
                    service.add_member(tenant, user)
                except Exception:  # seat limit reached
                    break
            service.record_usage(tenant, api_calls=random.randint(100, 4000),
                                 storage_mb=random.randint(50, 900))
        Subscription.objects.filter(status=Subscription.Status.TRIALING).update(
            status=Subscription.Status.ACTIVE)

    def _gateway(self):
        for name, base_url, prefix in SERVICES:
            service, _ = Service.objects.get_or_create(name=name, defaults={"base_url": base_url})
            route, _ = Route.objects.get_or_create(service=service, path_prefix=prefix,
                                                   defaults={"methods": "GET,POST,PUT,DELETE"})
            CircuitBreaker.objects.get_or_create(service=service)
            for _ in range(25):
                UpstreamCall.objects.create(
                    route=route, method="GET",
                    status_code=random.choices([200, 201, 404, 500], [88, 6, 4, 2])[0],
                    latency_ms=round(random.uniform(8, 240), 2),
                )

    def _kpis(self):
        today = timezone.localdate()
        for offset in range(14):
            day = today - timezone.timedelta(days=offset)
            KPISnapshot.objects.update_or_create(captured_for=day, defaults={
                "revenue": Decimal(random.randrange(120_000, 480_000)) / 10,
                "orders": random.randint(40, 220),
                "active_users": random.randint(300, 1500),
                "error_rate": round(random.uniform(0.01, 0.4), 3),
                "avg_response_ms": round(random.uniform(60, 140), 2),
            })
