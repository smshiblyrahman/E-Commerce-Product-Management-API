# apps/inventory/urls.py

from django.urls import path
from . import views

app_name = "inventory"

urlpatterns = [
    # Inventory list and alerts
    path("", views.InventoryListView.as_view(), name="inventory-list"),
    path("alerts/low-stock/", views.LowStockAlertView.as_view(), name="low-stock-alerts"),

    # Stock movement history
    path("movements/", views.StockMovementListView.as_view(), name="movement-list"),

    # Per-product inventory operations
    path(
        "<slug:product_slug>/",
        views.InventoryDetailView.as_view(),
        name="inventory-detail",
    ),
    path(
        "<slug:product_slug>/threshold/",
        views.InventoryUpdateThresholdView.as_view(),
        name="update-threshold",
    ),
    path(
        "<slug:product_slug>/add/",
        views.AddStockView.as_view(),
        name="add-stock",
    ),
    path(
        "<slug:product_slug>/remove/",
        views.RemoveStockView.as_view(),
        name="remove-stock",
    ),
    path(
        "<slug:product_slug>/adjust/",
        views.AdjustStockView.as_view(),
        name="adjust-stock",
    ),
]
