from django.db import models

# Create your models here.
from django.contrib.auth.models import AbstractUser
from django.conf import settings


class User(AbstractUser):
    ROLE_CHOICES = (
        ("customer", "Customer"),
        ("seller", "Seller"),
    )

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="customer")

    phone = models.CharField(max_length=10, unique=True)
    profile_picture = models.ImageField(upload_to="profiles/", blank=True, null=True)

    def __str__(self):
        return self.username


class SellerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="seller_profile",
    )
    business_name = models.CharField(max_length=255)
    business_address = models.TextField()
    gst_number = models.CharField(max_length=50)

    def __str__(self):
        return self.business_name

