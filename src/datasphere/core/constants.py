"""Domain constants and enumerations for DataSphere."""

from enum import StrEnum


class UserRole(StrEnum):
    """Built-in enterprise RBAC roles."""

    SUPER_ADMIN = "super_admin"
    ORG_ADMIN = "org_admin"
    DATA_ENGINEER = "data_engineer"
    BI_ANALYST = "bi_analyst"
    EXECUTIVE = "executive"
    VIEWER = "viewer"


class Permission(StrEnum):
    """Granular RBAC permissions across DataSphere modules."""

    USERS_READ = "users:read"
    USERS_WRITE = "users:write"
    USERS_DELETE = "users:delete"
    TENANTS_READ = "tenants:read"
    TENANTS_WRITE = "tenants:write"
    WORKSPACES_READ = "workspaces:read"
    WORKSPACES_WRITE = "workspaces:write"
    DATASETS_READ = "datasets:read"
    DATASETS_WRITE = "datasets:write"
    DATASETS_DELETE = "datasets:delete"
    DATASETS_EXPORT = "datasets:export"
    ANALYTICS_RUN = "analytics:run"
    ML_TRAIN = "ml:train"
    ML_PREDICT = "ml:predict"
    ETL_READ = "etl:read"
    ETL_WRITE = "etl:write"
    ETL_EXECUTE = "etl:execute"
    DASHBOARDS_READ = "dashboards:read"
    DASHBOARDS_WRITE = "dashboards:write"
    REPORTS_READ = "reports:read"
    REPORTS_GENERATE = "reports:generate"
    GOVERNANCE_READ = "governance:read"
    GOVERNANCE_WRITE = "governance:write"
    AUDIT_READ = "audit:read"
    ADMIN_SETTINGS = "admin:settings"


class DatasetFormat(StrEnum):
    """Supported dataset file formats."""

    CSV = "csv"
    EXCEL = "xlsx"
    JSON = "json"
    XML = "xml"
    SQLITE = "sqlite"


class DatasetStatus(StrEnum):
    """Lifecycle status of an ingested dataset."""

    PENDING = "pending"
    VALIDATED = "validated"
    PROCESSED = "processed"
    FAILED = "failed"
    ARCHIVED = "archived"


class PipelineStatus(StrEnum):
    """Execution status of an ETL pipeline or job."""

    IDLE = "idle"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ReportFormat(StrEnum):
    """Supported report export formats."""

    PDF = "pdf"
    EXCEL = "xlsx"
    CSV = "csv"
    JSON = "json"
    HTML = "html"


class ChartType(StrEnum):
    """Supported interactive chart types."""

    LINE = "line"
    BAR = "bar"
    AREA = "area"
    PIE = "pie"
    DONUT = "donut"
    SCATTER = "scatter"
    HEATMAP = "heatmap"
    BOX = "box"
    HISTOGRAM = "histogram"
    FUNNEL = "funnel"
    TREEMAP = "treemap"
    WATERFALL = "waterfall"
    GAUGE = "gauge"


class NotificationSeverity(StrEnum):
    """Notification severity levels."""

    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    CRITICAL = "critical"


class AuditAction(StrEnum):
    """Standardized audit log actions."""

    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    EXPORT = "export"
    EXECUTE = "execute"
    PERMISSION_CHANGE = "permission_change"
