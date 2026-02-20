from django.shortcuts import render
from reportlab.platypus import SimpleDocTemplate, Image
from reportlab.lib.pagesizes import A4
from django.http import HttpResponse
from products.models import Product, Category
from accounts.models import SellerProfile
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from products.permissions import IsSeller
from seller.serializers import (
    ProductCreateSerializer,
    CategorySerializer,
    SellerProductSerializer,
)
from rest_framework.parsers import MultiPartParser, FormParser


class DownloadBarcodeAPIView(APIView):
    def get(self, request, pk):
        product = Product.objects.get(pk=pk)
        response = HttpResponse(content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="barcode_{product.product_code}.pdf"'
        )
        doc = SimpleDocTemplate(response, pagesize=A4)
        elements = []
        elements.append(Image(product.barcode_image.path, width=200, height=100))

        doc.build(elements)
        return response


class SellerProductCreateAPIView(APIView):
    permission_classes = [IsSeller]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = ProductCreateSerializer(
            data=request.data, context={"request": request}
        )

        if serializer.is_valid():
            product = serializer.save()
            return Response(serializer.data, status=201)

        return Response(serializer.errors, status=400)


class CategoryListAPIView(APIView):
    def get(self, request):
        categories = Category.objects.all()
        serializer = CategorySerializer(categories, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class SellerProductListAPIView(APIView):
    permission_classes = [IsSeller]

    def get(self, request):

        try:
            seller_profile = SellerProfile.objects.get(user=request.user)
        except SellerProfile.DoesNotExist:
            return Response(
                {"detail": "Seller profile not found"}, status=status.HTTP_404_NOT_FOUND
            )

        products = Product.objects.filter(seller=seller_profile).order_by("-created_at")

        serializer = SellerProductSerializer(products, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

class SellerProductDetailAPIView(APIView):
    permission_classes = [IsSeller]

    def get(self, request, pk):

        product = (
            Product.objects
            .filter(id=pk, seller__user=request.user)
            .select_related("category")
            .prefetch_related("images")
            .first()
        )

        if not product:
            return Response(
                {"detail": "Product not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = SellerProductSerializer(product)
        return Response(serializer.data, status=status.HTTP_200_OK)
