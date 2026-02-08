# apps/products/tests/test_views.py

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.tests.factories import AdminFactory, ManagerFactory, UserFactory
from .factories import CategoryFactory, BrandFactory, ProductFactory


@pytest.mark.django_db
class TestProductList:
    def setup_method(self):
        self.client = APIClient()
        self.url = reverse("products:product-list")

    def test_list_products_public(self):
        """Public users should see only active products."""
        ProductFactory(status="active")
        ProductFactory(status="active")
        ProductFactory(status="draft")

        response = self.client.get(self.url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 2

    def test_search_products(self):
        ProductFactory(name="iPhone 15 Pro", status="active")
        ProductFactory(name="Samsung Galaxy S24", status="active")

        response = self.client.get(self.url, {"search": "iPhone"})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        assert "iPhone" in response.data["results"][0]["name"]

    def test_filter_by_price_range(self):
        from decimal import Decimal
        ProductFactory(price=Decimal("10.00"), status="active")
        ProductFactory(price=Decimal("50.00"), status="active")
        ProductFactory(price=Decimal("100.00"), status="active")

        response = self.client.get(self.url, {"min_price": 20, "max_price": 80})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1

    def test_filter_by_category(self):
        cat = CategoryFactory(slug="electronics")
        ProductFactory(category=cat, status="active")
        ProductFactory(status="active")

        response = self.client.get(self.url, {"category_slug": "electronics"})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1

    def test_pagination(self):
        for _ in range(25):
            ProductFactory(status="active")

        response = self.client.get(self.url, {"page_size": 10})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 10
        assert response.data["total_pages"] == 3

    def test_ordering(self):
        from decimal import Decimal
        ProductFactory(price=Decimal("30.00"), status="active", name="B Product")
        ProductFactory(price=Decimal("10.00"), status="active", name="A Product")

        response = self.client.get(self.url, {"ordering": "price"})
        assert response.status_code == status.HTTP_200_OK
        prices = [r["price"] for r in response.data["results"]]
        assert prices == sorted(prices)


@pytest.mark.django_db
class TestProductCRUD:
    def setup_method(self):
        self.client = APIClient()
        self.manager = ManagerFactory()
        self.viewer = UserFactory()
        self.category = CategoryFactory()
        self.brand = BrandFactory()

    def test_create_product_as_manager(self):
        self.client.force_authenticate(user=self.manager)
        data = {
            "name": "New Product",
            "sku": "NEW-001",
            "price": "49.99",
            "category": str(self.category.id),
            "brand": str(self.brand.id),
            "status": "active",
        }
        response = self.client.post(
            reverse("products:product-list"), data
        )
        assert response.status_code == status.HTTP_201_CREATED

    def test_create_product_as_viewer_forbidden(self):
        self.client.force_authenticate(user=self.viewer)
        data = {
            "name": "Forbidden Product",
            "sku": "FORBIDDEN-001",
            "price": "49.99",
        }
        response = self.client.post(
            reverse("products:product-list"), data
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_product(self):
        self.client.force_authenticate(user=self.manager)
        product = ProductFactory()
        url = reverse("products:product-detail", kwargs={"slug": product.slug})
        response = self.client.patch(url, {"price": "99.99"})
        assert response.status_code == status.HTTP_200_OK

    def test_delete_product(self):
        self.client.force_authenticate(user=self.manager)
        product = ProductFactory()
        url = reverse("products:product-detail", kwargs={"slug": product.slug})
        response = self.client.delete(url)
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_retrieve_product_detail(self):
        product = ProductFactory(status="active")
        url = reverse("products:product-detail", kwargs={"slug": product.slug})
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["sku"] == product.sku
