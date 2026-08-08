from drf_spectacular.utils import extend_schema
from rest_framework import filters, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.permissions import RolePermission

from .models import Category, Order, Product
from .serializers import (
    CategorySerializer,
    CheckoutSerializer,
    OrderSerializer,
    ProductSerializer,
)
from .services import OrderService, OutOfStockError


@extend_schema(tags=["Commerce"])
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.alive()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, RolePermission]
    allowed_roles = ("admin", "manager")


@extend_schema(tags=["Commerce"])
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.alive().select_related("category")
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ("name", "sku", "description")
    ordering_fields = ("price", "created_at", "rating")


@extend_schema(tags=["Commerce"])
class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer

    def get_queryset(self):
        qs = Order.objects.prefetch_related("items__product")
        if self.request.user.has_platform_role("admin", "manager"):
            return qs
        return qs.filter(customer=self.request.user)


@extend_schema(tags=["Commerce"], request=CheckoutSerializer, responses=OrderSerializer)
class CheckoutAPIView(APIView):
    def post(self, request):
        payload = CheckoutSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        service = OrderService()
        try:
            order = service.checkout(request.user, payload.validated_data.get("shipping_address", ""))
            service.pay(order)
        except (OutOfStockError, ValueError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
