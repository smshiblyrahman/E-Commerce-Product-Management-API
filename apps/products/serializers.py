# apps/products/serializers.py

from rest_framework import serializers
from .models import Category, Brand, Product, ProductImage


# ============================================================
# Category Serializers
# ============================================================

class CategorySerializer(serializers.ModelSerializer):
    """Full category serializer with children count."""
    children_count = serializers.SerializerMethodField()
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            "id", "name", "slug", "description", "parent",
            "is_active", "children_count", "product_count",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]

    def get_children_count(self, obj):
        return obj.children.count()

    def get_product_count(self, obj):
        return obj.products.filter(status="active").count()


class CategoryTreeSerializer(serializers.ModelSerializer):
    """Recursive serializer for category tree structure."""
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "children"]

    def get_children(self, obj):
        children = obj.children.filter(is_active=True)
        return CategoryTreeSerializer(children, many=True).data


# ============================================================
# Brand Serializers
# ============================================================

class BrandSerializer(serializers.ModelSerializer):
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Brand
        fields = [
            "id", "name", "slug", "description", "logo",
            "website", "is_active", "product_count",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]

    def get_product_count(self, obj):
        return obj.products.filter(status="active").count()


# ============================================================
# Product Image Serializers
# ============================================================

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "alt_text", "is_primary", "sort_order"]
        read_only_fields = ["id"]


# ============================================================
# Product Serializers
# ============================================================

class ProductListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for product listing — optimized
    to reduce database queries and response payload.
    """
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    brand_name = serializers.CharField(source="brand.name", read_only=True, default=None)
    primary_image = serializers.SerializerMethodField()
    is_on_sale = serializers.ReadOnlyField()
    discount_percentage = serializers.ReadOnlyField()
    stock_quantity = serializers.IntegerField(
        source="inventory.quantity", read_only=True, default=0
    )
    in_stock = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "sku", "short_description",
            "price", "compare_at_price", "is_on_sale", "discount_percentage",
            "category_name", "brand_name",
            "status", "is_featured",
            "primary_image", "stock_quantity", "in_stock",
            "created_at",
        ]

    def get_primary_image(self, obj):
        # Use prefetched images to avoid N+1 queries
        images = getattr(obj, "_prefetched_objects_cache", {}).get("images")
        if images is not None:
            primary = next((img for img in images if img.is_primary), None)
            if primary:
                request = self.context.get("request")
                if request:
                    return request.build_absolute_uri(primary.image.url)
                return primary.image.url
        else:
            primary = obj.images.filter(is_primary=True).first()
            if primary:
                request = self.context.get("request")
                if request:
                    return request.build_absolute_uri(primary.image.url)
                return primary.image.url
        return None

    def get_in_stock(self, obj):
        try:
            return obj.inventory.quantity > 0
        except Exception:
            return False


class ProductDetailSerializer(serializers.ModelSerializer):
    """
    Full product detail serializer with all related data.
    Used for single product retrieval.
    """
    category = CategorySerializer(read_only=True)
    brand = BrandSerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    is_on_sale = serializers.ReadOnlyField()
    discount_percentage = serializers.ReadOnlyField()
    profit_margin = serializers.ReadOnlyField()
    stock_quantity = serializers.IntegerField(
        source="inventory.quantity", read_only=True, default=0
    )
    created_by_email = serializers.CharField(
        source="created_by.email", read_only=True, default=None
    )

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "sku", "description", "short_description",
            "price", "compare_at_price", "cost_price",
            "is_on_sale", "discount_percentage", "profit_margin",
            "category", "brand", "tags",
            "status", "is_featured", "weight",
            "images", "stock_quantity",
            "created_by_email", "created_at", "updated_at",
        ]


class ProductCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating products.
    Accepts category/brand as UUID references.
    """

    class Meta:
        model = Product
        fields = [
            "name", "sku", "description", "short_description",
            "price", "compare_at_price", "cost_price",
            "category", "brand", "tags",
            "status", "is_featured", "weight",
        ]

    def validate_sku(self, value):
        """Ensure SKU uniqueness (case-insensitive)."""
        qs = Product.objects.filter(sku__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A product with this SKU already exists."
            )
        return value.upper()

    def validate(self, attrs):
        """Cross-field validation."""
        price = attrs.get("price", getattr(self.instance, "price", None))
        compare_at_price = attrs.get(
            "compare_at_price",
            getattr(self.instance, "compare_at_price", None),
        )

        if compare_at_price and price and compare_at_price <= price:
            raise serializers.ValidationError(
                {
                    "compare_at_price": (
                        "Compare-at price must be greater than the selling price."
                    )
                }
            )

        return attrs

    def create(self, validated_data):
        # Automatically set the creator
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            validated_data["created_by"] = request.user
        return super().create(validated_data)
