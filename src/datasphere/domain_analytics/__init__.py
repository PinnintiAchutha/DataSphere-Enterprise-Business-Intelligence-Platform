"""Domain-specific enterprise analytics modules."""

from datasphere.domain_analytics.inventory_employee_marketing import (
    EmployeeAnalyticsService,
    InventoryAnalyticsService,
    MarketingAnalyticsService,
)
from datasphere.domain_analytics.sales_finance_customer import (
    CustomerAnalyticsService,
    FinancialAnalyticsService,
    SalesAnalyticsService,
)

__all__ = [
    "SalesAnalyticsService",
    "FinancialAnalyticsService",
    "CustomerAnalyticsService",
    "InventoryAnalyticsService",
    "EmployeeAnalyticsService",
    "MarketingAnalyticsService",
]
