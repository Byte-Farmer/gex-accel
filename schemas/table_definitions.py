"""
Table schema definitions for account_feature_store and customer_feature_store tables.
Based on the production schemas from the scope document.
"""

from typing import Dict, List, Optional
from pydantic import BaseModel


class ColumnDefinition(BaseModel):
    name: str
    data_type: str
    description: str
    nullable: bool = True


class TableSchema(BaseModel):
    name: str
    columns: List[ColumnDefinition]

    def get_column(self, column_name: str) -> Optional[ColumnDefinition]:
        """Get column definition by name"""
        for col in self.columns:
            if col.name.lower() == column_name.lower():
                return col
        return None

    def validate_column_exists(self, column_name: str) -> bool:
        """Check if column exists in table"""
        return self.get_column(column_name) is not None


# Account Feature Store Schema
ACCOUNT_FEATURE_STORE = TableSchema(
    name="account_feature_store",
    columns=[
        ColumnDefinition(name="customer_id", data_type="string", description="Unique customer identifier (primary key)",
                         nullable=False),
        ColumnDefinition(name="account_reference", data_type="string", description="External account reference number",
                         nullable=False),
        ColumnDefinition(name="primary_holder_id", data_type="string", description="Primary account holder identifier",
                         nullable=False),
        ColumnDefinition(name="secondary_holder_id", data_type="string",
                         description="Secondary account holder identifier (nullable)", nullable=True),
        ColumnDefinition(name="account_status", data_type="string",
                         description="Current account status (Active, Closed, Suspended, Pending)", nullable=True),
        ColumnDefinition(name="account_open_date", data_type="date", description="Date when account was first opened",
                         nullable=True),
        ColumnDefinition(name="last_payment_date", data_type="date", description="Most recent payment received date",
                         nullable=True),
        ColumnDefinition(name="next_statement_date", data_type="date",
                         description="Next billing statement generation date", nullable=True),
        ColumnDefinition(name="is_joint_ownership", data_type="boolean",
                         description="Whether account has multiple owners", nullable=True),
        ColumnDefinition(name="is_high_risk", data_type="boolean", description="Risk flag for enhanced monitoring",
                         nullable=True),
        ColumnDefinition(name="credit_limit", data_type="decimal(12,2)", description="Maximum credit limit approved",
                         nullable=True),
        ColumnDefinition(name="current_balance", data_type="decimal(12,2)", description="Outstanding balance amount",
                         nullable=True),
        ColumnDefinition(name="minimum_payment", data_type="decimal(10,2)",
                         description="Required minimum payment amount", nullable=True),
        ColumnDefinition(name="total_payments_ytd", data_type="decimal(12,2)",
                         description="Total payments received this year", nullable=True),
        ColumnDefinition(name="active_card_count", data_type="integer", description="Number of active payment cards",
                         nullable=True),
        ColumnDefinition(name="months_on_books", data_type="integer",
                         description="Number of months since account opening", nullable=True),
        ColumnDefinition(name="days_past_due", data_type="integer", description="Current days past due (0 if current)",
                         nullable=True),
        ColumnDefinition(name="credit_utilization", data_type="decimal(5,2)",
                         description="Current utilization percentage (0-100)", nullable=True),
        ColumnDefinition(name="beh_score", data_type="integer", description="Internal payment behavior score (300-850)",
                         nullable=True),
        ColumnDefinition(name="risk_tier", data_type="string",
                         description="Risk classification (Low, Medium, High, Critical)", nullable=True),
        ColumnDefinition(name="payment_history_12m", data_type="string",
                         description="12-month payment pattern code (C=Current, L=Late, etc.)", nullable=True),
        ColumnDefinition(name="payment_history_24m", data_type="string", description="24-month payment pattern code",
                         nullable=True),
        ColumnDefinition(name="branch_code", data_type="string", description="Originating branch identifier",
                         nullable=True),
        ColumnDefinition(name="product_type", data_type="string",
                         description="Account product type (Standard, Premium, Business)", nullable=True),
    ]
)

# Customer Feature Store Schema
CUSTOMER_FEATURE_STORE = TableSchema(
    name="customer_feature_store",
    columns=[
        ColumnDefinition(name="customer_master_id", data_type="string",
                         description="Master customer identifier (primary key)", nullable=False),
        ColumnDefinition(name="cif_number", data_type="string", description="Customer Information File unique number",
                         nullable=True),
        ColumnDefinition(name="zip_code", data_type="string", description="Customer primary residence postal code",
                         nullable=True),
        ColumnDefinition(name="overdraft_count_mtd", data_type="integer",
                         description="Number of overdrafts month-to-date", nullable=True),
        ColumnDefinition(name="overdraft_count_3m", data_type="integer",
                         description="Number of overdrafts in last 3 months", nullable=True),
        ColumnDefinition(name="overdraft_count_12m", data_type="integer",
                         description="Number of overdrafts in last 12 months", nullable=True),
        ColumnDefinition(name="checking_avg_balance", data_type="decimal(12,2)",
                         description="Average daily balance in checking accounts", nullable=True),
        ColumnDefinition(name="savings_avg_balance", data_type="decimal(12,2)",
                         description="Average daily balance in savings accounts", nullable=True),
        ColumnDefinition(name="checking_current_balance", data_type="decimal(12,2)",
                         description="Current balance across all checking accounts", nullable=True),
        ColumnDefinition(name="savings_current_balance", data_type="decimal(12,2)",
                         description="Current balance across all savings accounts", nullable=True),
        ColumnDefinition(name="cd_current_balance", data_type="decimal(12,2)",
                         description="Current balance in certificates of deposit", nullable=True),
        ColumnDefinition(name="retirement_current_balance", data_type="decimal(12,2)",
                         description="Current balance in retirement accounts", nullable=True),
        ColumnDefinition(name="checking_cycle_avg_balance", data_type="decimal(12,2)",
                         description="Average cycle balance for checking accounts", nullable=True),
        ColumnDefinition(name="savings_cycle_avg_balance", data_type="decimal(12,2)",
                         description="Average cycle balance for savings accounts", nullable=True),
        ColumnDefinition(name="cd_prior_year_avg_balance", data_type="decimal(12,2)",
                         description="Average CD balance from previous year", nullable=True),
        ColumnDefinition(name="retirement_prior_year_avg_balance", data_type="decimal(12,2)",
                         description="Average retirement balance from previous year", nullable=True),
        ColumnDefinition(name="checking_account_count", data_type="integer",
                         description="Total number of active checking accounts", nullable=True),
        ColumnDefinition(name="savings_account_count", data_type="integer",
                         description="Total number of active savings accounts", nullable=True),
        ColumnDefinition(name="cd_account_count", data_type="integer",
                         description="Total number of active certificate accounts", nullable=True),
        ColumnDefinition(name="retirement_account_count", data_type="integer",
                         description="Total number of retirement accounts", nullable=True),
        ColumnDefinition(name="returned_items_mtd", data_type="integer",
                         description="Number of returned items month-to-date", nullable=True),
        ColumnDefinition(name="returned_checks_ytd", data_type="integer",
                         description="Number of returned checks year-to-date", nullable=True),
        ColumnDefinition(name="customer_tenure_months", data_type="integer",
                         description="Number of months as bank customer", nullable=True),
        ColumnDefinition(name="relationship_tier", data_type="string",
                         description="Customer relationship level (Basic, Silver, Gold, Platinum)", nullable=True),
        ColumnDefinition(name="primary_branch_id", data_type="string", description="Customer's primary banking branch",
                         nullable=True),
        ColumnDefinition(name="last_transaction_date", data_type="date",
                         description="Date of most recent account activity", nullable=True),
        ColumnDefinition(name="kyc_verification_date", data_type="date",
                         description="Know Your Customer verification date", nullable=True),
        ColumnDefinition(name="risk_rating", data_type="string",
                         description="Customer risk assessment (Low, Medium, High)", nullable=True),
        ColumnDefinition(name="total_relationship_value", data_type="decimal(15,2)",
                         description="Sum of all account balances", nullable=True),
        ColumnDefinition(name="monthly_fee_waivers", data_type="integer",
                         description="Number of fee waivers granted this month", nullable=True),
    ]
)

# Registry of all available tables
TABLE_REGISTRY: Dict[str, TableSchema] = {
    "account_feature_store": ACCOUNT_FEATURE_STORE,
    "customer_feature_store": CUSTOMER_FEATURE_STORE
}


def get_table_schema(table_name: str) -> Optional[TableSchema]:
    """Get table schema by name"""
    return TABLE_REGISTRY.get(table_name.lower())


def validate_table_exists(table_name: str) -> bool:
    """Check if table exists in registry"""
    return table_name.lower() in TABLE_REGISTRY


def get_all_table_names() -> List[str]:
    """Get list of all available table names"""
    return list(TABLE_REGISTRY.keys())