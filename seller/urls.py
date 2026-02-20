from django.urls import path
from seller import views

urlpatterns = [
    path("products/create/", views.SellerProductCreateAPIView.as_view()),
    path("categories/", views.CategoryListAPIView.as_view()),
    path("products/", views.SellerProductListAPIView.as_view()),
    path("products/<int:pk>/", views.SellerProductDetailAPIView.as_view()),
]
