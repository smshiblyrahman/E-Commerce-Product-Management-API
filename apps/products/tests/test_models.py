# apps/products/tests/test_models.py

import pytest
from decimal import Decimal

from .factories import CategoryFactory, BrandFactory, ProductFactory


@pytest.mark.django_db
class TestCategoryModel:
    def test_create_category(self):
        category = CategoryFactory(name="Electronics")
        assert category.name == "Electronics"
        assert category.slug == "electronics" or category.slug.startswith("category-")
        assert category.is_active is True

    def test_category_full_path(self):
        parent = CategoryFactory(name="Electronics")
        child = CategoryFactory(name="Phones", parent=parent)
        assert "Electronics" in child.full_path
        assert "Phones" in child.full_path

    def test_category_str(self):
        category = CategoryFactory(name="Test Category")
        assert str(category) == "Test Category"


@pytest.mark.django_db
class TestBrandModel:
    def test_create_brand(self):
        brand = BrandFactory(name="Apple")
        assert brand.name == "Apple"
        assert brand.is_active is True

    def test_brand_str(self):
        brand = BrandFactory(name="Test Brand")
        assert str(brand) == "Test Brand"


@pytest.mark.django_db
class TestProductModel:
    def test_create_product(self):
        product = ProductFactory()
        assert product.name is not None
        assert product.sku is not None
        assert product.price == Decimal("29.99")

    def test_product_is_on_sale(self):
        product = ProductFactory(
            price=Decimal("79.99"),
            compare_at_price=Decimal("99.99"),
        )
        assert product.is_on_sale is True
        assert product.discount_percentage > 0

    def test_product_not_on_sale(self):
        product = ProductFactory(price=Decimal("50.00"), compare_at_price=None)
        assert product.is_on_sale is False
        assert product.discount_percentage == 0

    def test_product_profit_margin(self):
        product = ProductFactory(
            price=Decimal("100.00"),
            cost_price=Decimal("60.00"),
        )
        assert product.profit_margin == 40.0

    def test_product_str(self):
        product = ProductFactory(name="Test Product", sku="TEST-001")
        assert "Test Product" in str(product)
        assert "TEST-001" in str(product)

    def test_product_auto_slug(self):
        product = ProductFactory(name="My New Product", slug="")
        product.save()
        assert product.slug is not None
        assert len(product.slug) > 0

    def test_inventory_created_on_product_creation(self):
        """Test that inventory is auto-created via signal."""
        product = ProductFactory()
        assert hasattr(product, "inventory")
        assert product.inventory.quantity == 0
