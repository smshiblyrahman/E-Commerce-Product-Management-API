# apps/products/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Product


@receiver(post_save, sender=Product)
def create_inventory_on_product_creation(sender, instance, created, **kwargs):
    """
    Automatically create an Inventory record when a new Product is created.
    This ensures every product always has an associated inventory entry.
    """
    if created:
        from apps.inventory.models import Inventory
        Inventory.objects.get_or_create(
            product=instance,
            defaults={"quantity": 0, "low_stock_threshold": 10},
        )
