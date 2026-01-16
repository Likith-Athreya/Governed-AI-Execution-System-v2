from typing import List, Dict, Any
from pydantic import BaseModel, Field
from langchain_core.tools import tool

class SQLPlan(BaseModel):
    intent: str = Field(description="User's intent or goal")
    action: str = Field(description="Action to take")
    sql: str = Field(description="SQL query (SELECT or UPDATE)")

class PolicyConfig(BaseModel):
    max_rows: int | None = Field(default=None, description="Maximum rows allowed")
    deny_pii: bool = Field(default=False, description="Deny access to PII data")
    blocked_columns: List[str] = Field(default_factory=list, description="List of blocked column names")
    allowed_tables: List[str] = Field(default_factory=list, description="List of allowed table names")

PII_KEYWORDS = ['name', 'email', 'phone', 'address', 'ssn', 'id']

def classify_columns(columns: List[str]) -> Dict[str, str]:
    """Classify columns for PII detection"""
    return {col: 'PII' if any(k in col.lower() for k in PII_KEYWORDS) else 'PUBLIC' for col in columns}

@tool
def get_schema() -> str:
    """Get database schema with table and column names"""
    from api.server import SCHEMA
    return ", ".join(f"{t}({', '.join(c)})" for t, c in SCHEMA.items())

@tool
def check_pii(column_name: str) -> str:
    """Check if a column name contains PII"""
    is_pii = any(k in column_name.lower() for k in PII_KEYWORDS)
    return f"{column_name}: {'PII - will be blocked' if is_pii else 'PUBLIC - safe to access'}"

@tool  
def validate_sql(sql: str) -> str:
    """Validate SQL query for safety before execution"""
    sql_upper = sql.strip().upper()
    if not (sql_upper.startswith("SELECT") or sql_upper.startswith("UPDATE")):
        return "INVALID: Only SELECT and UPDATE queries allowed"
    dangerous = ["DROP", "DELETE", "INSERT", "ALTER", "CREATE", "TRUNCATE"]
    for kw in dangerous:
        if kw in sql_upper:
            return f"INVALID: Dangerous keyword '{kw}' detected"
    return "VALID: Query is safe to execute"

AGENT_TOOLS = [get_schema, check_pii, validate_sql]