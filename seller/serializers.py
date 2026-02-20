from rest_framework import serializers
from products.models import Product,ProductImage,Category
from products.serializers import ProductImageSerializer


class ProductCreateSerializer(serializers.ModelSerializer):
    images = serializers.ListField(
        child=serializers.ImageField(),
        write_only=True,
        required=False
    )

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "category",
            "description",
            "price",
            "discount_price",
            "stock_quantity",
            "images",
        ]

    def create(self, validated_data):
        images = validated_data.pop("images", [])
        seller = self.context["request"].user.seller_profile

        product = Product.objects.create(
            seller=seller,
            **validated_data
        )

        for index, image in enumerate(images):
            ProductImage.objects.create(
                product=product,
                image=image,
                is_primary=(index == 0)  
            )

        return product
    
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]
        
class SellerProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    
    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "description",
            "price",
            "discount_price",
            "stock_quantity",
            "is_active",
            "barcode_image",
            "product_code",
            "category",
            "category_name",
            "images",   
        ]
 