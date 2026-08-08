from django.urls import path

from . import views

app_name = "ecommerce"

urlpatterns = [
    path("", views.ProductListView.as_view(), name="products"),
    path("p/<slug:slug>/", views.ProductDetailView.as_view(), name="product-detail"),
    path("cart/", views.CartView.as_view(), name="cart"),
    path("cart/add/<slug:slug>/", views.CartAddView.as_view(), name="cart-add"),
    path("cart/remove/<uuid:item_id>/", views.CartRemoveView.as_view(), name="cart-remove"),
    path("checkout/", views.CheckoutView.as_view(), name="checkout"),
    path("orders/", views.OrderListView.as_view(), name="orders"),
    path("orders/<uuid:pk>/", views.OrderDetailView.as_view(), name="order-detail"),
]
