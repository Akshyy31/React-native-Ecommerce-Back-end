from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from accounts import views

urlpatterns = [
    path("register/customer/", views.CustomerRegisterView.as_view()),
    path("register/seller/", views.SellerRegisterView.as_view()),
    path('login/',views.LoginView.as_view()),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]
