"""Storefront MVT views - class based, service backed."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import DetailView, ListView, TemplateView, View

from src.analytics.models import Event
from src.core.models import AuditLog

from .models import Order, Product
from .services import CartService, OrderService, OutOfStockError


class ProductListView(ListView):
    template_name = "ecommerce/product_list.html"
    context_object_name = "products"
    paginate_by 	= 9

    def get_queryset(self):
        qs = Product.objects.alive().select_related("category")
        term = self.request.GET.get("q", "")
        category = self.request.GET.get("category")
        qs = qs.search(term) if term else qs
        if category:
            qs = qs.filter(category__slug=category)
        return qs.order_by("-is_featured", "name")

    def get_context_data(self, **kwargs):
        from .models import Category

        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.alive()
        context["q"] = self.request.GET.get("q", "")
        return context


class ProductDetailView(DetailView):
    template_name = "ecommerce/product_detail.html"
    context_object_name = "product"
    queryset = Product.objects.alive().select_related("category")

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        Event.log("product_view", user=request.user, sku=self.object.sku)
        return response


class CartView(LoginRequiredMixin, TemplateView):
    template_name = "ecommerce/cart.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["cart"] = CartService(self.request.user).cart
        return context


class CartAddView(LoginRequiredMixin, View):
    def post(self, request, slug):
        product = get_object_or_404(Product.objects.alive(), slug=slug)
        try:
            CartService(request.user).add(product, int(request.POST.get("quantity", 1)))
            messages.success(request, f"{product.name} added to cart.")
        except (OutOfStockError, ValueError) as exc:
            messages.error(request, str(exc))
        return redirect(request.POST.get("next") or "ecommerce:cart")


class CartRemoveView(LoginRequiredMixin, View):
    def post(self, request, item_id):
        CartService(request.user).remove(item_id)
        messages.info(request, "Item removed.")
        return redirect("ecommerce:cart")


class CheckoutView(LoginRequiredMixin, View):
    def post(self, request):
        try:
            order = OrderService().checkout(request.user, request.POST.get("shipping_address", ""))
            OrderService().pay(order)
            AuditLog.record(request, AuditLog.Action.CREATE, "ecommerce.Order",
                            reference=order.reference)
            messages.success(request, f"Order {order.reference} placed and paid.")
            return redirect("ecommerce:order-detail", pk=order.pk)
        except (OutOfStockError, ValueError) as exc:
            messages.error(request, str(exc))
            return redirect("ecommerce:cart")


class OrderListView(LoginRequiredMixin, ListView):
    template_name = "ecommerce/order_list.html"
    context_object_name = "orders"
    paginate_by = 15

    def get_queryset(self):
        qs = Order.objects.select_related("customer").prefetch_related("items")
        if not self.request.user.has_platform_role("admin", "manager"):
            qs = qs.filter(customer=self.request.user)
        return qs


class OrderDetailView(LoginRequiredMixin, DetailView):
    template_name = "ecommerce/order_detail.html"
    context_object_name = "order"
    success_url = reverse_lazy("ecommerce:orders")

    def get_queryset(self):
        qs = Order.objects.prefetch_related("items__product")
        if not self.request.user.has_platform_role("admin", "manager"):
            qs = qs.filter(customer=self.request.user)
        return qs
