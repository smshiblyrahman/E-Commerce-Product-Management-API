# E-Commerce Product Management API

A production-grade E-Commerce Product Management API built with Django REST Framework, PostgreSQL, JWT authentication, and Docker.

## Features

- **Custom User Model** with email-based authentication
- **Role-Based Access Control** (Admin, Manager, Viewer)
- **JWT Authentication** with token refresh and blacklisting
- **Product Management** with categories, brands, and images
- **Inventory Management** with stock tracking and audit trails
- **Advanced Filtering** with django-filter
- **Full-text Search** across products
- **Pagination** with customizable page sizes
- **OpenAPI Documentation** (Swagger UI & ReDoc)
- **Comprehensive Test Suite** with pytest

## Tech Stack

- Python 3.12
- Django 5.1
- Django REST Framework 3.15
- PostgreSQL 16
- Docker & Docker Compose
- JWT (Simple JWT)
- drf-spectacular (OpenAPI)

## Quick Start

### Prerequisites

- Docker & Docker Compose installed
- Git

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd ecommerce-api
```

2. Copy environment file:
```bash
cp .env.example .env
```

3. Build and start containers:
```bash
docker-compose build
docker-compose up -d
```

4. The API will be available at `http://localhost:8000`

### Default Superuser

- Email: `admin@ecommerce.com`
- Password: `AdminPass123!`

## API Documentation

- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/
- **OpenAPI Schema**: http://localhost:8000/api/schema/
- **Django Admin**: http://localhost:8000/admin/

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register/` | Register new user |
| POST | `/api/v1/auth/login/` | Login (get tokens) |
| POST | `/api/v1/auth/token/refresh/` | Refresh access token |
| POST | `/api/v1/auth/logout/` | Logout (blacklist token) |
| GET/PATCH | `/api/v1/auth/profile/` | User profile |
| POST | `/api/v1/auth/change-password/` | Change password |

### Products
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/products/` | List products |
| POST | `/api/v1/products/` | Create product (Manager+) |
| GET | `/api/v1/products/{slug}/` | Get product details |
| PATCH | `/api/v1/products/{slug}/` | Update product (Manager+) |
| DELETE | `/api/v1/products/{slug}/` | Delete product (Manager+) |
| GET | `/api/v1/products/featured/` | Featured products |
| GET | `/api/v1/products/stats/` | Product statistics (Manager+) |

### Categories & Brands
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/products/categories/` | List categories |
| GET | `/api/v1/products/categories/tree/` | Category tree |
| GET | `/api/v1/products/brands/` | List brands |

### Inventory
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/inventory/` | List inventory (Manager+) |
| GET | `/api/v1/inventory/alerts/low-stock/` | Low stock alerts |
| GET | `/api/v1/inventory/movements/` | Stock movement history |
| POST | `/api/v1/inventory/{slug}/add/` | Add stock |
| POST | `/api/v1/inventory/{slug}/remove/` | Remove stock |
| POST | `/api/v1/inventory/{slug}/adjust/` | Adjust stock |

## Running Tests

```bash
# Run all tests
docker-compose exec web pytest

# Run with coverage
docker-compose exec web pytest --cov=apps -v

# Run specific test file
docker-compose exec web pytest apps/accounts/tests/test_views.py -v
```

## Development Commands

```bash
# View logs
docker-compose logs -f web

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Django shell
docker-compose exec web python manage.py shell

# Stop containers
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

## Project Structure

```
ecommerce-api/
├── docker/
│   ├── Dockerfile
│   └── entrypoint.sh
├── docker-compose.yml
├── requirements.txt
├── manage.py
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── accounts/      # User management & auth
│   ├── products/      # Product catalog
│   └── inventory/     # Stock management
└── utils/
    ├── models.py      # Base models
    ├── pagination.py  # Custom pagination
    └── exceptions.py  # Exception handling
```

## License

MIT License
