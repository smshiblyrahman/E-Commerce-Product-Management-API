# apps/products/urls.py

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views

app_name = "products"

router = DefaultRouter()
router.register(r"categories", views.CategoryViewSet, basename="category")
router.register(r"brands", views.BrandViewSet, basename="brand")
router.register(r"", views.ProductViewSet, basename="product")

urlpatterns = [
    path("", include(router.urls)),
]
