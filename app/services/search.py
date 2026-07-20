import uuid
from typing import List

from sqlalchemy.orm import Session

from app.models.crm import Customer
from app.models.employee import Employee
from app.models.inventory import Product
from app.models.procurement import Vendor
from app.schemas.platform import SearchResultItem


class SearchService:
    """
    Baseline keyword search across the most-queried entities, using
    case-insensitive substring matching. This is intentionally simple —
    a dedicated search engine (Elasticsearch/OpenSearch/Meilisearch) is
    the right upgrade once query volume or relevance needs outgrow SQL
    ILIKE, but that's a Phase 9+ concern, not a Foundation-tier one.
    """

    def __init__(self, db: Session, tenant_id: uuid.UUID):
        self.db = db
        self.tenant_id = tenant_id

    def search(self, query: str, limit_per_type: int = 10) -> List[SearchResultItem]:
        pattern = f"%{query}%"
        results: List[SearchResultItem] = []

        customers = (
            self.db.query(Customer)
            .filter(Customer.tenant_id == self.tenant_id, Customer.name.ilike(pattern))
            .limit(limit_per_type).all()
        )
        results += [
            SearchResultItem(entity_type="Customer", entity_id=c.id, label=c.name, subtitle=c.email)
            for c in customers
        ]

        employees = (
            self.db.query(Employee)
            .filter(Employee.tenant_id == self.tenant_id, Employee.full_name.ilike(pattern))
            .limit(limit_per_type).all()
        )
        results += [
            SearchResultItem(entity_type="Employee", entity_id=e.id, label=e.full_name, subtitle=e.designation)
            for e in employees
        ]

        products = (
            self.db.query(Product)
            .filter(
                Product.tenant_id == self.tenant_id,
                (Product.name.ilike(pattern)) | (Product.sku.ilike(pattern)),
            )
            .limit(limit_per_type).all()
        )
        results += [
            SearchResultItem(entity_type="Product", entity_id=p.id, label=p.name, subtitle=p.sku)
            for p in products
        ]

        vendors = (
            self.db.query(Vendor)
            .filter(Vendor.tenant_id == self.tenant_id, Vendor.name.ilike(pattern))
            .limit(limit_per_type).all()
        )
        results += [
            SearchResultItem(entity_type="Vendor", entity_id=v.id, label=v.name, subtitle=v.email)
            for v in vendors
        ]

        return results
