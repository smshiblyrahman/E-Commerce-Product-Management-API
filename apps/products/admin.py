# apps/products/admin.py

from django.contrib import admin
from .models import Category, Brand, Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ["image", "alt_text", "is_primary", "sort_order"]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "parent", "is_active", "created_at"]
    list_filter = ["is_active", "parent"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ["name", "is_active", "website", "created_at"]
    list_filter = ["is_active"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        "name", "sku", "price", "status",
        "category", "brand", "is_featured", "created_at",
    ]
    list_filter = ["status", "is_featured", "category", "brand", "created_at"]
    search_fields = ["name", "sku", "description"]
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ["created_at", "updated_at", "created_by"]
    inlines = [ProductImageInline]
    list_per_page = 25

    fieldsets = (
        ("Basic Info", {"fields": ("name", "slug", "sku", "description", "short_description")}),
        ("Pricing", {"fields": ("price", "compare_at_price", "cost_price")}),
        ("Classification", {"fields": ("category", "brand", "tags")}),
        ("Status", {"fields": ("status", "is_featured")}),
        ("Physical", {"fields": ("weight",)}),
        ("Metadata", {"fields": ("created_by", "created_at", "updated_at")}),
    )
