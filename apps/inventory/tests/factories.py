# apps/inventory/tests/factories.py

import factory
from apps.inventory.models import Inventory
from apps.products.tests.factories import ProductFactory


class InventoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Inventory
        django_get_or_create = ("product",)

    product = factory.SubFactory(ProductFactory)
    quantity = 100
    low_stock_threshold = 10
