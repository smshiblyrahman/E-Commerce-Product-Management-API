# apps/products/tests/test_filters.py

import pytest
from decimal import Decimal
from django.urls import reverse
from rest_framework.test import APIClient

from .factories import CategoryFactory, BrandFactory, ProductFactory


@pytest.mark.django_db
class TestProductFilters:
    def setup_method(self):
        self.client = APIClient()
        self.url = reverse("products:product-list")

    def test_filter_by_brand_slug(self):
        brand = BrandFactory(slug="apple")
        ProductFactory(brand=brand, status="active")
        ProductFactory(status="active")

        response = self.client.get(self.url, {"brand_slug": "apple"})
        assert response.data["count"] == 1

    def test_filter_featured(self):
        ProductFactory(is_featured=True, status="active")
        ProductFactory(is_featured=False, status="active")

        response = self.client.get(self.url, {"is_featured": "true"})
        assert response.data["count"] == 1

    def test_filter_on_sale(self):
        ProductFactory(
            price=Decimal("50.00"),
            compare_at_price=Decimal("100.00"),
            status="active",
        )
        ProductFactory(price=Decimal("50.00"), compare_at_price=None, status="active")

        response = self.client.get(self.url, {"is_on_sale": "true"})
        assert response.data["count"] == 1

    def test_filter_in_stock(self):
        product_in_stock = ProductFactory(status="active")
        product_in_stock.inventory.quantity = 10
        product_in_stock.inventory.save()

        product_out_of_stock = ProductFactory(status="active")
        product_out_of_stock.inventory.quantity = 0
        product_out_of_stock.inventory.save()

        response = self.client.get(self.url, {"in_stock": "true"})
        assert response.data["count"] == 1

    def test_filter_by_tags(self):
        ProductFactory(tags="phone,apple,5g", status="active")
        ProductFactory(tags="laptop,windows", status="active")

        response = self.client.get(self.url, {"tags": "apple"})
        assert response.data["count"] == 1
