# apps/inventory/views.py

import logging

from django.db import models
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.accounts.permissions import IsManagerOrAdmin
from .models import Inventory, StockMovement
from .serializers import (
    AddStockSerializer,
    AdjustStockSerializer,
    InventorySerializer,
    InventoryUpdateSerializer,
    RemoveStockSerializer,
    StockMovementSerializer,
)
from .services import InventoryService

logger = logging.getLogger(__name__)


@extend_schema(tags=["Inventory"])
class InventoryListView(generics.ListAPIView):
    """
    List all inventory records with filtering by stock status.
    Query params: ?status=low_stock | in_stock | out_of_stock
    """
    serializer_class = InventorySerializer
    permission_classes = [IsManagerOrAdmin]

    def get_queryset(self):
        qs = Inventory.objects.select_related("product").all()

        stock_status = self.request.query_params.get("status")
        if stock_status == "out_of_stock":
            qs = qs.filter(quantity__lte=0)
        elif stock_status == "low_stock":
            qs = qs.filter(
                quantity__gt=0,
                quantity__lte=models.F("low_stock_threshold"),
            )
        elif stock_status == "in_stock":
            qs = qs.filter(quantity__gt=models.F("low_stock_threshold"))

        return qs.order_by("quantity")


@extend_schema(tags=["Inventory"])
class InventoryDetailView(generics.RetrieveAPIView):
    """Retrieve inventory details for a specific product."""
    serializer_class = InventorySerializer
    permission_classes = [IsManagerOrAdmin]
    queryset = Inventory.objects.select_related("product").all()
    lookup_field = "product__slug"
    lookup_url_kwarg = "product_slug"


@extend_schema(tags=["Inventory"])
class InventoryUpdateThresholdView(APIView):
    """Update the low-stock threshold for a product's inventory."""
    permission_classes = [IsManagerOrAdmin]

    def patch(self, request, product_slug):
        try:
            inventory = Inventory.objects.select_related("product").get(
                product__slug=product_slug
            )
        except Inventory.DoesNotExist:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Inventory not found."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = InventoryUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        inventory.low_stock_threshold = serializer.validated_data["low_stock_threshold"]
        inventory.save(update_fields=["low_stock_threshold", "updated_at"])

        return Response(InventorySerializer(inventory).data)


@extend_schema(tags=["Inventory - Stock Operations"])
class AddStockView(APIView):
    """Add stock to a product's inventory."""
    permission_classes = [IsManagerOrAdmin]

    def post(self, request, product_slug):
        try:
            inventory = Inventory.objects.select_related("product").get(
                product__slug=product_slug
            )
        except Inventory.DoesNotExist:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Inventory not found."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = AddStockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            movement = InventoryService.add_stock(
                inventory=inventory,
                quantity=serializer.validated_data["quantity"],
                reference=serializer.validated_data.get("reference", ""),
                notes=serializer.validated_data.get("notes", ""),
                performed_by=request.user,
            )
        except Exception as e:
            return Response(
                {"error": {"code": "BAD_REQUEST", "message": str(e)}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Refresh from DB
        inventory.refresh_from_db()

        return Response(
            {
                "message": f"Stock added successfully. New quantity: {inventory.quantity}",
                "inventory": InventorySerializer(inventory).data,
                "movement": StockMovementSerializer(movement).data,
            },
            status=status.HTTP_200_OK,
        )


@extend_schema(tags=["Inventory - Stock Operations"])
class RemoveStockView(APIView):
    """Remove stock from a product's inventory."""
    permission_classes = [IsManagerOrAdmin]

    def post(self, request, product_slug):
        try:
            inventory = Inventory.objects.select_related("product").get(
                product__slug=product_slug
            )
        except Inventory.DoesNotExist:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Inventory not found."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RemoveStockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            movement = InventoryService.remove_stock(
                inventory=inventory,
                quantity=serializer.validated_data["quantity"],
                movement_type=serializer.validated_data.get("movement_type", "sold"),
                reference=serializer.validated_data.get("reference", ""),
                notes=serializer.validated_data.get("notes", ""),
                performed_by=request.user,
            )
        except Exception as e:
            return Response(
                {"error": {"code": "BAD_REQUEST", "message": str(e)}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        inventory.refresh_from_db()

        return Response(
            {
                "message": f"Stock removed successfully. New quantity: {inventory.quantity}",
                "inventory": InventorySerializer(inventory).data,
                "movement": StockMovementSerializer(movement).data,
            },
            status=status.HTTP_200_OK,
        )


@extend_schema(tags=["Inventory - Stock Operations"])
class AdjustStockView(APIView):
    """Manually adjust stock to a specific quantity."""
    permission_classes = [IsManagerOrAdmin]

    def post(self, request, product_slug):
        try:
            inventory = Inventory.objects.select_related("product").get(
                product__slug=product_slug
            )
        except Inventory.DoesNotExist:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Inventory not found."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = AdjustStockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            movement = InventoryService.adjust_stock(
                inventory=inventory,
                new_quantity=serializer.validated_data["new_quantity"],
                notes=serializer.validated_data.get("notes", ""),
                performed_by=request.user,
            )
        except Exception as e:
            return Response(
                {"error": {"code": "BAD_REQUEST", "message": str(e)}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        inventory.refresh_from_db()

        return Response(
            {
                "message": f"Stock adjusted to {inventory.quantity}.",
                "inventory": InventorySerializer(inventory).data,
                "movement": StockMovementSerializer(movement).data,
            },
            status=status.HTTP_200_OK,
        )


@extend_schema(tags=["Inventory - History"])
class StockMovementListView(generics.ListAPIView):
    """
    View stock movement history.
    Filter by product_slug or movement_type.
    """
    serializer_class = StockMovementSerializer
    permission_classes = [IsManagerOrAdmin]

    def get_queryset(self):
        qs = StockMovement.objects.select_related(
            "inventory__product", "performed_by"
        ).all()

        product_slug = self.request.query_params.get("product")
        if product_slug:
            qs = qs.filter(inventory__product__slug=product_slug)

        movement_type = self.request.query_params.get("type")
        if movement_type:
            qs = qs.filter(movement_type=movement_type)

        return qs


@extend_schema(tags=["Inventory"])
class LowStockAlertView(generics.ListAPIView):
    """Returns all products that are at or below their low-stock threshold."""
    serializer_class = InventorySerializer
    permission_classes = [IsManagerOrAdmin]

    def get_queryset(self):
        return (
            Inventory.objects.select_related("product")
            .filter(quantity__lte=models.F("low_stock_threshold"), quantity__gt=0)
            .order_by("quantity")
        )
