# apps/products/views.py

import logging

from django.db.models import Prefetch, Q
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

from apps.accounts.permissions import IsManagerOrAdmin
from .filters import ProductFilter
from .models import Brand, Category, Product, ProductImage
from .serializers import (
    BrandSerializer,
    CategorySerializer,
    CategoryTreeSerializer,
    ProductCreateUpdateSerializer,
    ProductDetailSerializer,
    ProductImageSerializer,
    ProductListSerializer,
)

logger = logging.getLogger(__name__)


# ============================================================
# Category Views
# ============================================================

@extend_schema(tags=["Categories"])
@extend_schema_view(
    list=extend_schema(summary="List all categories"),
    retrieve=extend_schema(summary="Retrieve a category"),
    create=extend_schema(summary="Create a category (Manager+)"),
    update=extend_schema(summary="Update a category (Manager+)"),
    partial_update=extend_schema(summary="Partially update a category (Manager+)"),
    destroy=extend_schema(summary="Delete a category (Manager+)"),
)
class CategoryViewSet(viewsets.ModelViewSet):
    """CRUD operations for product categories."""
    serializer_class = CategorySerializer
    lookup_field = "slug"
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at"]

    def get_queryset(self):
        qs = Category.objects.all()
        if self.action in ["list", "retrieve"]:
            qs = qs.filter(is_active=True)
        return qs

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.AllowAny()]
        return [IsManagerOrAdmin()]

    @extend_schema(summary="Get category tree structure")
    @action(detail=False, methods=["get"], url_path="tree")
    def tree(self, request):
        """Returns hierarchical category tree (root categories with nested children)."""
        root_categories = Category.objects.filter(
            parent__isnull=True, is_active=True
        )
        serializer = CategoryTreeSerializer(root_categories, many=True)
        return Response(serializer.data)


# ============================================================
# Brand Views
# ============================================================

@extend_schema(tags=["Brands"])
@extend_schema_view(
    list=extend_schema(summary="List all brands"),
    retrieve=extend_schema(summary="Retrieve a brand"),
    create=extend_schema(summary="Create a brand (Manager+)"),
    update=extend_schema(summary="Update a brand (Manager+)"),
    partial_update=extend_schema(summary="Partially update a brand (Manager+)"),
    destroy=extend_schema(summary="Delete a brand (Manager+)"),
)
class BrandViewSet(viewsets.ModelViewSet):
    """CRUD operations for product brands."""
    serializer_class = BrandSerializer
    lookup_field = "slug"
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at"]

    def get_queryset(self):
        qs = Brand.objects.all()
        if self.action in ["list", "retrieve"]:
            qs = qs.filter(is_active=True)
        return qs

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.AllowAny()]
        return [IsManagerOrAdmin()]


# ============================================================
# Product Views
# ============================================================

@extend_schema(tags=["Products"])
@extend_schema_view(
    list=extend_schema(
        summary="List products with filtering, search, and pagination",
        parameters=[
            OpenApiParameter(
                name="search",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description="Search in product name, description, and SKU",
            ),
        ],
    ),
    retrieve=extend_schema(summary="Retrieve full product details"),
    create=extend_schema(summary="Create a product (Manager+)"),
    update=extend_schema(summary="Update a product (Manager+)"),
    partial_update=extend_schema(summary="Partially update a product (Manager+)"),
    destroy=extend_schema(summary="Delete a product (Manager+)"),
)
class ProductViewSet(viewsets.ModelViewSet):
    """
    Complete CRUD for products with advanced filtering,
    full-text search, and optimized queries.
    """
    filterset_class = ProductFilter
    search_fields = ["name", "description", "short_description", "sku", "tags"]
    ordering_fields = [
        "name", "price", "created_at", "updated_at", "sku",
    ]
    ordering = ["-created_at"]
    lookup_field = "slug"

    def get_queryset(self):
        """
        Optimized queryset with select_related and prefetch_related
        to minimize database queries (N+1 prevention).
        """
        qs = Product.objects.select_related(
            "category", "brand", "created_by", "inventory"
        ).prefetch_related(
            Prefetch(
                "images",
                queryset=ProductImage.objects.order_by("sort_order"),
            )
        )

        # Public endpoints only show active products
        if self.action in ["list", "retrieve"]:
            if not (
                self.request.user.is_authenticated
                and self.request.user.is_manager
            ):
                qs = qs.filter(status=Product.Status.ACTIVE)

        return qs

    def get_serializer_class(self):
        if self.action == "list":
            return ProductListSerializer
        if self.action in ["create", "update", "partial_update"]:
            return ProductCreateUpdateSerializer
        return ProductDetailSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.AllowAny()]
        return [IsManagerOrAdmin()]

    def perform_create(self, serializer):
        product = serializer.save(created_by=self.request.user)
        logger.info(
            f"Product created: {product.name} (SKU: {product.sku}) "
            f"by {self.request.user.email}"
        )

    def perform_update(self, serializer):
        product = serializer.save()
        logger.info(
            f"Product updated: {product.name} (SKU: {product.sku}) "
            f"by {self.request.user.email}"
        )

    @extend_schema(
        summary="Upload images for a product",
        request=ProductImageSerializer(many=True),
        responses={201: ProductImageSerializer(many=True)},
    )
    @action(
        detail=True,
        methods=["post"],
        url_path="images",
        parser_classes=[MultiPartParser, FormParser],
        permission_classes=[IsManagerOrAdmin],
    )
    def upload_images(self, request, slug=None):
        """Upload one or more images for a product."""
        product = self.get_object()
        images = request.FILES.getlist("image")

        if not images:
            return Response(
                {"error": {"code": "BAD_REQUEST", "message": "No images provided."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        created_images = []
        for i, image_file in enumerate(images):
            img = ProductImage.objects.create(
                product=product,
                image=image_file,
                alt_text=request.data.get("alt_text", product.name),
                is_primary=(i == 0 and not product.images.filter(is_primary=True).exists()),
                sort_order=product.images.count() + i,
            )
            created_images.append(img)

        serializer = ProductImageSerializer(
            created_images, many=True, context={"request": request}
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(summary="Get featured products")
    @action(detail=False, methods=["get"], url_path="featured")
    def featured(self, request):
        """Returns featured active products."""
        qs = self.get_queryset().filter(
            status=Product.Status.ACTIVE,
            is_featured=True,
        )[:12]
        serializer = ProductListSerializer(
            qs, many=True, context={"request": request}
        )
        return Response(serializer.data)

    @extend_schema(summary="Get product statistics (Manager+)")
    @action(
        detail=False,
        methods=["get"],
        url_path="stats",
        permission_classes=[IsManagerOrAdmin],
    )
    def stats(self, request):
        """Returns aggregate product statistics."""
        from django.db.models import Avg, Count, Max, Min, Sum

        stats = Product.objects.aggregate(
            total_products=Count("id"),
            active_products=Count("id", filter=Q(status="active")),
            draft_products=Count("id", filter=Q(status="draft")),
            archived_products=Count("id", filter=Q(status="archived")),
            avg_price=Avg("price"),
            min_price=Min("price"),
            max_price=Max("price"),
            featured_count=Count("id", filter=Q(is_featured=True)),
        )

        # Round decimal values
        for key in ["avg_price", "min_price", "max_price"]:
            if stats[key] is not None:
                stats[key] = round(float(stats[key]), 2)

        return Response(stats)
