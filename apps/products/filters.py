# apps/products/filters.py

import django_filters
from django.db import models
from .models import Product, Category


class ProductFilter(django_filters.FilterSet):
    """
    Advanced filtering for products.
    Supports range filters, exact matches, and lookups.
    """

    # Price range
    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte")

    # Category (by slug or ID)
    category_slug = django_filters.CharFilter(
        field_name="category__slug", lookup_expr="exact"
    )
    category_id = django_filters.UUIDFilter(field_name="category__id")

    # Brand
    brand_slug = django_filters.CharFilter(
        field_name="brand__slug", lookup_expr="exact"
    )
    brand_id = django_filters.UUIDFilter(field_name="brand__id")

    # Status
    status = django_filters.ChoiceFilter(choices=Product.Status.choices)

    # Boolean
    is_featured = django_filters.BooleanFilter()
    is_on_sale = django_filters.BooleanFilter(method="filter_is_on_sale")

    # Tags (contains)
    tags = django_filters.CharFilter(field_name="tags", lookup_expr="icontains")

    # Date range
    created_after = django_filters.DateTimeFilter(
        field_name="created_at", lookup_expr="gte"
    )
    created_before = django_filters.DateTimeFilter(
        field_name="created_at", lookup_expr="lte"
    )

    # Stock availability
    in_stock = django_filters.BooleanFilter(method="filter_in_stock")

    class Meta:
        model = Product
        fields = [
            "status", "is_featured", "category_slug", "category_id",
            "brand_slug", "brand_id", "tags",
        ]

    def filter_is_on_sale(self, queryset, name, value):
        if value:
            return queryset.filter(
                compare_at_price__isnull=False,
                compare_at_price__gt=models.F("price"),
            )
        return queryset

    def filter_in_stock(self, queryset, name, value):
        if value:
            return queryset.filter(inventory__quantity__gt=0)
        return queryset.filter(inventory__quantity=0)
