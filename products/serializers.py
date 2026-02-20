from rest_framework import serializers
from .models import Product, ProductImage, Order, OrderItem, Review
from django.db import transaction
from .models import Order, OrderItem, CartItem, Cart
from django.db.models import Avg
from decimal import Decimal




class ProductImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductImage
        fields = ["id", "image", "is_primary"]

class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, required=False)

    class Meta:
        model = Product
        fields = "__all__"

class ProductListSerializer(serializers.ModelSerializer):
    primary_image = serializers.SerializerMethodField()
    rating = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "name", "price", "discount_price", "rating", "primary_image"]

    def get_primary_image(self, obj):
        primary = obj.images.filter(is_primary=True).first()
        if primary:
            return primary.image.url
        return None

    def get_rating(self, obj):
        return round(obj.avg_rating or 0, 1)


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ["id", "product", "rating", "comment", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        user = self.context["request"].user
        product = attrs.get("product")
        if Review.objects.filter(product=product, user=user).exists():
            raise serializers.ValidationError("You have already reviewed this product.")
        return attrs

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class ProductDetailSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)
    category = serializers.CharField(source="category.name", read_only=True)
    rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "description",
            "price",
            "discount_price",
            "stock_quantity",
            "category",
            "seller",
            "rating",
            "review_count",
            "images",
            "reviews",
            "created_at",
        ]

    def get_rating(self, obj):
        avg = obj.reviews.aggregate(avg=Avg("rating"))["avg"]
        return round(avg or 0, 1)

    def get_review_count(self, obj):
        return obj.reviews.count()


class CartItemSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="product.name", read_only=True)
    price = serializers.SerializerMethodField()
    primary_image = serializers.SerializerMethodField()
    item_total = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = [
            "id",
            "product",
            "name",
            "price",
            "quantity",
            "primary_image",
            "item_total",
        ]

    def get_price(self, obj):
        return obj.product.discount_price or obj.product.price

    def get_primary_image(self, obj):
        primary = obj.product.images.filter(is_primary=True).first()
        if primary:
            return primary.image.url
        return None

    def get_item_total(self, obj):
        price = obj.product.discount_price or obj.product.price
        return price * obj.quantity


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()
    tax = serializers.SerializerMethodField()
    shipping = serializers.SerializerMethodField()
    total = serializers.SerializerMethodField()
    total_items = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = [
            "items",
            "subtotal",
            "tax",
            "shipping",
            "total",
            "total_items",
        ]

    def get_subtotal(self, obj):
        return sum(
            (item.product.discount_price or item.product.price) * item.quantity
            for item in obj.items.all()
        )

    def get_tax(self, obj):
        return self.get_subtotal(obj) * Decimal("0.05")

    def get_shipping(self, obj):
        subtotal = self.get_subtotal(obj)
        return Decimal("50") if subtotal < 1000 else Decimal("0")

    def get_total(self, obj):
        return self.get_subtotal(obj) + self.get_tax(obj) + self.get_shipping(obj)

    def get_total_items(self, obj):
        return sum(item.quantity for item in obj.items.all())


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_image = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_name", "product_image", "quantity", "price"]

   
    def get_product_image(self, obj):
        primary = obj.product.images.filter(is_primary=True).first()
        if primary:
            return primary.image.url
        return None

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "status", "total_amount", "created_at", "items"]
