from django.urls import path
from products import views

urlpatterns = [
    path("products/", views.ProductListAPIView.as_view(), name="product-list"),
    path("product/detail/<int:pk>/", views.ProductDetailAPIView.as_view()),
    path("products/cart/add/", views.AddToCartAPIView.as_view()),
    path("cart/item/<int:pk>/", views.RemoveFromCartAPIView.as_view()),
    path("cart/items/", views.CartView.as_view(), name="user-cart-items"),
    path("cart/items/<int:item_id>/", views.UpdateCartItemView.as_view()),
    path("checkout/", views.CheckoutView.as_view()),
     path("orders/", views.UserOrderListAPIView.as_view(), name="user-orders"),
]
