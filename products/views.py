from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.paginator import Paginator
from .models import Product, CartItem, Cart, Address
from .serializers import *
from rest_framework.pagination import PageNumberPagination
from django.db.models import Avg, Value, FloatField, Count
from django.db.models.functions import Coalesce
from rest_framework.permissions import AllowAny, IsAuthenticated
from products.permissions import IsCustomer
from django.shortcuts import get_object_or_404


class ProductListAPIView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        category = request.query_params.get("category")
        min_price = request.query_params.get("min_price")
        max_price = request.query_params.get("max_price")
        rating = request.query_params.get("rating")

        products = (
            Product.objects.filter(is_active=True)
            .annotate(
                avg_rating=Coalesce(
                    Avg("reviews__rating"), Value(0), output_field=FloatField()
                )
            )
            .prefetch_related("images")
        )
        if category:
            products = products.filter(category__name__iexact=category)

        if min_price:
            products = products.filter(price__gte=min_price)

        if max_price:
            products = products.filter(price__lte=max_price)

        if rating:
            products = products.filter(avg_rating__gte=rating)

        paginator = PageNumberPagination()
        paginator.page_size = 12

        result_page = paginator.paginate_queryset(products, request)
        serializer = ProductListSerializer(result_page, many=True)

        return paginator.get_paginated_response(serializer.data)


class ProductDetailAPIView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, pk):
        try:
            product = (
                Product.objects.filter(is_active=True)
                .select_related("category", "seller")
                .prefetch_related("images", "reviews__user")
                .annotate(
                    avg_rating=Coalesce(
                        Avg("reviews__rating"), Value(0), output_field=FloatField()
                    ),
                    review_count=Count("reviews"),
                )
                .get(pk=pk)
            )
        except Product.DoesNotExist:
            return Response(
                {"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = ProductDetailSerializer(product)
        return Response(serializer.data)


class AddToCartAPIView(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        print("USER:", request.user)
        print("AUTH:", request.auth)

        product_id = request.data.get("product_id")
        quantity = int(request.data.get("quantity", 1))

        if quantity <= 0:
            return Response({"error": "Invalid quantity"}, status=400)

        try:
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return Response({"error": "Invalid product"}, status=404)

        if quantity > product.stock_quantity:
            return Response({"error": "Not enough stock"}, status=400)

        cart, _ = Cart.objects.get_or_create(user=request.user)

        cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)

        if not created:
            cart_item.quantity += quantity
        else:
            cart_item.quantity = quantity

        if cart_item.quantity > product.stock_quantity:
            return Response({"error": "Stock exceeded"}, status=400)

        cart_item.save()

        return Response({"message": "Added to cart"})


class RemoveFromCartAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        cart_item = CartItem.objects.filter(pk=pk, cart__user=request.user).first()

        if not cart_item:
            return Response(
                {"error": "Item not found in your cart"},
                status=status.HTTP_404_NOT_FOUND,
            )

        cart_item.delete()

        return Response(
            {"message": "Item removed from cart"}, status=status.HTTP_200_OK
        )


class CartView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)

        cart = (
            Cart.objects.filter(user=request.user)
            .prefetch_related("items__product__images")
            .first()
        )

        serializer = CartSerializer(cart)
        return Response(serializer.data)


class UpdateCartItemView(APIView):
    permission_classes = [IsCustomer]

    def patch(self, request, item_id):
        cart = Cart.objects.get(user=request.user)
        item = get_object_or_404(CartItem, id=item_id, cart=cart)
        quantity = request.data.get("quantity")
        if quantity is None:
            return Response(
                {"error": "Quantity required"}, status=status.HTTP_400_BAD_REQUEST
            )
        try:
            quantity = int(quantity)
        except ValueError:
            return Response(
                {"error": "Invalid quantity"}, status=status.HTTP_400_BAD_REQUEST
            )

        if quantity < 1:
            item.delete()
        elif quantity > item.product.stock_quantity:
            return Response(
                {"error": "Not enough stock"}, status=status.HTTP_400_BAD_REQUEST
            )
        else:
            item.quantity = quantity
            item.save()

        # Return updated full cart
        serializer = CartSerializer(cart)
        return Response(serializer.data)


class CheckoutView(APIView):
    permission_classes = [IsCustomer]

    @transaction.atomic
    def post(self, request):

        address = Address.objects.create(
            user=request.user,
            full_name=request.data.get("full_name"),
            phone=request.data.get("phone"),
            address_line=request.data.get("address_line"),
            city=request.data.get("city"),
            state=request.data.get("state"),
            postal_code=request.data.get("postal_code"),
        )

        cart = Cart.objects.prefetch_related("items__product").get(user=request.user)

        if not cart.items.exists():
            return Response({"error": "Cart is empty"}, status=400)

        total = Decimal("0")

        for item in cart.items.all():
            if item.quantity > item.product.stock_quantity:
                return Response(
                    {"error": f"{item.product.name} is out of stock"}, status=400
                )

        for item in cart.items.all():
            price = item.product.discount_price or item.product.price
            total += price * item.quantity

        order = Order.objects.create(
            user=request.user,
            total_amount=total,
            status="pending",
            shipping_address=address,
        )

        for item in cart.items.all():
            price = item.product.discount_price or item.product.price

            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=price,
            )

            item.product.stock_quantity -= item.quantity
            item.product.save()

        cart.items.all().delete()

        return Response(
            {"message": "Order placed successfully", "order_id": order.id}, status=201
        )


class UserOrderListAPIView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        orders = (
            Order.objects.filter(user=request.user)
            .prefetch_related("items__product")
            .order_by("-created_at")
        )

        serializer = OrderSerializer(orders, many=True, context={"request": request})
        return Response({"orders": serializer.data}, status=status.HTTP_200_OK)
