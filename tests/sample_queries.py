"""
Sample production SQL queries for testing the SQL to GEX conversion system.
Based on real validation queries from the scope document.
"""

# Sample queries from the scope document mapped to expectation types
SAMPLE_QUERIES = {

    # Uniqueness Checks
    "duplicate_customer_ids": {
        "sql": "SELECT customer_id, COUNT(*) FROM account_feature_store GROUP BY customer_id HAVING COUNT(*) > 1;",
        "table": "account_feature_store",
        "description": "Detect duplicate customer IDs",
        "expected_gex_type": "expect_column_values_to_be_unique",
        "validation_type": "uniqueness"
    },

    "duplicate_account_references": {
        "sql": "SELECT account_reference, COUNT(*) FROM account_feature_store GROUP BY account_reference HAVING COUNT(*) > 1;",
        "table": "account_feature_store",
        "description": "Detect duplicate account references",
        "expected_gex_type": "expect_column_values_to_be_unique",
        "validation_type": "uniqueness"
    },

    # Null Value Checks
    "null_required_fields": {
        "sql": "SELECT * FROM account_feature_store WHERE customer_id IS NULL OR account_reference IS NULL OR primary_holder_id IS NULL;",
        "table": "account_feature_store",
        "description": "Check for nulls in non-nullable fields",
        "expected_gex_type": "expect_column_values_to_not_be_null",
        "validation_type": "null_check"
    },

    "missing_payment_date": {
        "sql": "SELECT * FROM account_feature_store WHERE last_payment_date IS NULL AND current_balance > 0;",
        "table": "account_feature_store",
        "description": "Missing last payment date despite non-zero balance",
        "expected_gex_type": "expect_column_values_to_not_be_null",
        "validation_type": "null_check"
    },

    "active_accounts_missing_statement_date": {
        "sql": "SELECT * FROM account_feature_store WHERE account_status = 'Active' AND next_statement_date IS NULL;",
        "table": "account_feature_store",
        "description": "Active accounts with no next statement date",
        "expected_gex_type": "expect_column_values_to_not_be_null",
        "validation_type": "null_check"
    },

    "missing_product_type": {
        "sql": "SELECT * FROM account_feature_store WHERE product_type IS NULL;",
        "table": "account_feature_store",
        "description": "Missing product type",
        "expected_gex_type": "expect_column_values_to_not_be_null",
        "validation_type": "null_check"
    },

    # Value Set Validations
    "invalid_account_status": {
        "sql": "SELECT DISTINCT account_status FROM account_feature_store WHERE account_status NOT IN ('Active', 'Closed', 'Suspended', 'Pending');",
        "table": "account_feature_store",
        "description": "Invalid account status values",
        "expected_gex_type": "expect_column_values_to_be_in_set",
        "validation_type": "value_set"
    },

    "invalid_risk_tier": {
        "sql": "SELECT DISTINCT risk_tier FROM account_feature_store WHERE risk_tier NOT IN ('Low', 'Medium', 'High', 'Critical');",
        "table": "account_feature_store",
        "description": "Invalid risk tier values",
        "expected_gex_type": "expect_column_values_to_be_in_set",
        "validation_type": "value_set"
    },

    # Range Validations
    "invalid_credit_utilization": {
        "sql": "SELECT * FROM account_feature_store WHERE credit_utilization < 0 OR credit_utilization > 100;",
        "table": "account_feature_store",
        "description": "Invalid credit utilization values",
        "expected_gex_type": "expect_column_values_to_be_between",
        "validation_type": "range_validation"
    },

    "invalid_behavior_score": {
        "sql": "SELECT * FROM account_feature_store WHERE beh_score < 300 OR beh_score > 850;",
        "table": "account_feature_store",
        "description": "Behavior score outside valid range",
        "expected_gex_type": "expect_column_values_to_be_between",
        "validation_type": "range_validation"
    },

    # Pattern Matching - Negative Values
    "negative_financial_values": {
        "sql": "SELECT * FROM account_feature_store WHERE current_balance < 0 OR minimum_payment < 0 OR total_payments_ytd < 0;",
        "table": "account_feature_store",
        "description": "Negative financial values",
        "expected_gex_type": "expect_column_values_to_be_between",
        "validation_type": "range_validation"
    },

    # Pattern Matching - Payment History Codes
    "invalid_payment_history": {
        "sql": "SELECT * FROM account_feature_store WHERE REGEXP_LIKE(payment_history_12m, '[^CLDN]') OR REGEXP_LIKE(payment_history_24m, '[^CLDN]');",
        "table": "account_feature_store",
        "description": "Invalid payment history codes",
        "expected_gex_type": "expect_column_values_to_match_like_pattern",
        "validation_type": "pattern_matching"
    },

    # Aggregate/Business Logic Validations
    "minimum_payment_exceeds_balance": {
        "sql": "SELECT * FROM account_feature_store WHERE minimum_payment > current_balance;",
        "table": "account_feature_store",
        "description": "Minimum payment exceeds current balance",
        "expected_gex_type": "expect_column_pair_values_a_to_be_greater_than_b",
        "validation_type": "pairwise"
    },

    "balance_exceeds_credit_limit": {
        "sql": "SELECT * FROM account_feature_store WHERE current_balance > credit_limit;",
        "table": "account_feature_store",
        "description": "Current balance exceeds credit limit",
        "expected_gex_type": "expect_column_pair_values_a_to_be_greater_than_b",
        "validation_type": "pairwise"
    },

    # Joint Ownership Logic
    "joint_ownership_missing_secondary": {
        "sql": "SELECT * FROM account_feature_store WHERE is_joint_ownership = 'Y' AND secondary_holder_id IS NULL;",
        "table": "account_feature_store",
        "description": "Joint ownership but no secondary holder",
        "expected_gex_type": "expect_compound",
        "validation_type": "custom"
    },

    "single_owner_with_secondary": {
        "sql": "SELECT * FROM account_feature_store WHERE is_joint_ownership = 'N' AND secondary_holder_id IS NOT NULL;",
        "table": "account_feature_store",
        "description": "Single owner with secondary holder present",
        "expected_gex_type": "expect_compound",
        "validation_type": "custom"
    },

    # Risk Tier Consistency
    "high_risk_flag_mismatch": {
        "sql": "SELECT * FROM account_feature_store WHERE is_high_risk = 'Y' AND risk_tier NOT IN ('High', 'Critical');",
        "table": "account_feature_store",
        "description": "High risk flag but mismatched risk tier",
        "expected_gex_type": "expect_compound",
        "validation_type": "custom"
    },

    # Active Account Logic
    "active_account_zero_cards": {
        "sql": "SELECT * FROM account_feature_store WHERE account_status = 'Active' AND active_card_count = 0;",
        "table": "account_feature_store",
        "description": "Active account but zero cards",
        "expected_gex_type": "expect_compound",
        "validation_type": "custom"
    },

    # Date Logic with Oracle Functions
    "months_on_books_mismatch": {
        "sql": """SELECT customer_id, account_open_date, months_on_books, 
                 MONTHS_BETWEEN(SYSDATE, account_open_date) AS expected_months 
                 FROM account_feature_store 
                 WHERE ABS(months_on_books - MONTHS_BETWEEN(SYSDATE, account_open_date)) > 1;""",
        "table": "account_feature_store",
        "description": "Mismatch between months_on_books and actual account age",
        "expected_gex_type": "expect_column_pair_values_to_be_equal",
        "validation_type": "pairwise"
    },

    "closed_accounts_past_due": {
        "sql": "SELECT * FROM account_feature_store WHERE account_status = 'Closed' AND days_past_due > 0;",
        "table": "account_feature_store",
        "description": "Closed accounts with days past due",
        "expected_gex_type": "expect_compound",
        "validation_type": "custom"
    },

    "future_statement_date": {
        "sql": "SELECT * FROM account_feature_store WHERE next_statement_date < TRUNC(SYSDATE);",
        "table": "account_feature_store",
        "description": "Next statement date is in the past",
        "expected_gex_type": "expect_column_values_to_be_between",
        "validation_type": "range_validation"
    },

    "future_account_open_date": {
        "sql": "SELECT * FROM account_feature_store WHERE account_open_date > TRUNC(SYSDATE);",
        "table": "account_feature_store",
        "description": "Account open date in future",
        "expected_gex_type": "expect_column_values_to_be_between",
        "validation_type": "range_validation"
    },

    # Customer Table Examples
    "customer_negative_overdrafts": {
        "sql": "SELECT * FROM customer_feature_store WHERE overdraft_count_mtd < 0 OR overdraft_count_3m < 0 OR overdraft_count_12m < 0;",
        "table": "customer_feature_store",
        "description": "Negative overdraft counts",
        "expected_gex_type": "expect_column_values_to_be_between",
        "validation_type": "range_validation"
    },

    "customer_negative_balances": {
        "sql": "SELECT * FROM customer_feature_store WHERE checking_current_balance < 0 OR savings_current_balance < 0;",
        "table": "customer_feature_store",
        "description": "Negative account balances",
        "expected_gex_type": "expect_column_values_to_be_between",
        "validation_type": "range_validation"
    }
}

# Batch test data
BATCH_TEST_QUERIES = [
    {
        "sql_query": SAMPLE_QUERIES["duplicate_customer_ids"]["sql"],
        "table_name": SAMPLE_QUERIES["duplicate_customer_ids"]["table"]
    },
    {
        "sql_query": SAMPLE_QUERIES["null_required_fields"]["sql"],
        "table_name": SAMPLE_QUERIES["null_required_fields"]["table"]
    },
    {
        "sql_query": SAMPLE_QUERIES["invalid_account_status"]["sql"],
        "table_name": SAMPLE_QUERIES["invalid_account_status"]["table"]
    },
    {
        "sql_query": SAMPLE_QUERIES["invalid_credit_utilization"]["sql"],
        "table_name": SAMPLE_QUERIES["invalid_credit_utilization"]["table"]
    }
]


def get_sample_query(query_name: str) -> dict:
    """Get a specific sample query by name"""
    return SAMPLE_QUERIES.get(query_name)


def get_all_sample_queries() -> dict:
    """Get all sample queries"""
    return SAMPLE_QUERIES


def get_queries_by_type(validation_type: str) -> dict:
    """Get sample queries filtered by validation type"""
    return {
        name: query for name, query in SAMPLE_QUERIES.items()
        if query.get("validation_type") == validation_type
    }


def get_batch_test_data() -> list:
    """Get batch test data for testing multiple conversions"""
    return BATCH_TEST_QUERIES