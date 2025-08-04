"""
GEX mapper module for routing SQL analysis results to appropriate Great Expectations types.
Maps SQL validation patterns to equivalent GEX expectation configurations.
"""

import re
import logging
from typing import Dict, Any, List
from templates.gex_templates import get_available_expectations

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GEXMapper:
    """Maps SQL validation patterns to Great Expectations expectation types"""

    def __init__(self):
        self.mapping_rules = self._initialize_mapping_rules()
        self.pattern_matchers = self._initialize_pattern_matchers()

    def map_to_gex_expectation(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main entry point for mapping SQL analysis to GEX expectation type
        Returns mapping result with expectation type and confidence
        """

        validation_type = analysis_result.get("validation_type", "").lower()
        sql_query = analysis_result.get("original_sql", "")
        business_intent = analysis_result.get("business_intent", "")

        # Try LLM suggestion first
        llm_suggestion = analysis_result.get("suggested_gex_type", "")
        if llm_suggestion and self._is_valid_expectation_type(llm_suggestion):
            mapping_result = {
                "expectation_type": llm_suggestion,
                "mapping_confidence": analysis_result.get("confidence_score", 0.8),
                "mapping_method": "llm_suggestion",
                "fallback_options": [],
                "mapping_notes": "Using LLM recommended expectation type"
            }
        else:
            # Use rule-based mapping
            mapping_result = self._apply_mapping_rules(analysis_result)

        # Add pattern-specific enhancements
        mapping_result = self._enhance_with_pattern_matching(mapping_result, sql_query)

        # Validate mapping result
        mapping_result = self._validate_mapping_result(mapping_result, analysis_result)

        logger.info(
            f"Mapped {validation_type} to {mapping_result['expectation_type']} with confidence {mapping_result['mapping_confidence']}")

        return mapping_result

    def _is_valid_expectation_type(self, expectation_type: str) -> bool:
        """Check if expectation type is supported"""
        return expectation_type in get_available_expectations()

    def _initialize_mapping_rules(self) -> Dict[str, Dict[str, Any]]:
        """Initialize mapping rules from SQL patterns to GEX expectations"""

        return {
            # Null value checks
            "null_check": {
                "primary": "expect_column_values_to_not_be_null",
                "confidence": 0.95,
                "patterns": ["IS NULL", "IS NOT NULL", "NVL(", "missing.*null", "not.*null"]
            },

            # Uniqueness validations
            "uniqueness": {
                "primary": "expect_column_values_to_be_unique",
                "confidence": 0.9,
                "patterns": ["GROUP BY.*HAVING COUNT", "duplicate", "unique", "DISTINCT"]
            },

            # Range validations
            "range_validation": {
                "primary": "expect_column_values_to_be_between",
                "confidence": 0.85,
                "patterns": ["BETWEEN", ">=.*AND.*<=", ">.*<", "range", "min.*max"]
            },

            # Value set validations
            "value_set": {
                "primary": "expect_column_values_to_be_in_set",
                "confidence": 0.9,
                "patterns": ["IN\\s*\\(", "NOT IN\\s*\\(", "valid.*value", "allowed.*value"]
            },

            # Row count validations
            "row_count": {
                "primary": "expect_table_row_count_to_equal",
                "confidence": 0.85,
                "patterns": ["COUNT\\(\\*\\)", "table.*count", "number.*row"]
            },

            # Pattern matching
            "pattern_matching": {
                "primary": "expect_column_values_to_match_like_pattern",
                "confidence": 0.8,
                "patterns": ["LIKE", "REGEXP_LIKE", "pattern", "format.*check"]
            },

            # Statistical validations
            "statistical": {
                "primary": "expect_column_mean_to_be_between",
                "confidence": 0.75,
                "patterns": ["AVG\\(", "MEAN", "average", "statistical"]
            },

            # Aggregate validations
            "aggregate": {
                "primary": "expect_column_min_to_be_between",
                "confidence": 0.8,
                "patterns": ["MIN\\(", "MAX\\(", "SUM\\(", "aggregate"]
            },

            # Pairwise column comparisons
            "pairwise": {
                "primary": "expect_column_pair_values_a_to_be_greater_than_b",
                "confidence": 0.8,
                "patterns": [">=.*column", "column.*>.*column", "compare.*column"]
            },

            # Custom complex validations
            "custom": {
                "primary": "expect_compound",
                "confidence": 0.6,
                "patterns": ["complex", "multiple.*condition", "business.*rule"]
            }
        }

    def _initialize_pattern_matchers(self) -> Dict[str, Dict[str, Any]]:
        """Initialize SQL pattern matchers for specific expectation types"""

        return {
            # Specific patterns that override general rules
            "having_count_greater_than_one": {
                "expectation": "expect_column_values_to_be_unique",
                "confidence": 0.95,
                "pattern": r"HAVING\s+COUNT\s*\(\s*\*\s*\)\s*>\s*1",
                "note": "HAVING COUNT(*) > 1 indicates duplicate detection - convert to uniqueness check"
            },

            "select_star_where_null": {
                "expectation": "expect_column_values_to_not_be_null",
                "confidence": 0.9,
                "pattern": r"SELECT\s+\*.*WHERE.*IS\s+NULL",
                "note": "Selecting rows with NULL values - convert to null validation"
            },

            "negative_balance_check": {
                "expectation": "expect_column_values_to_be_between",
                "confidence": 0.85,
                "pattern": r"WHERE.*balance.*<\s*0",
                "note": "Negative balance check - convert to range validation"
            },

            "status_value_check": {
                "expectation": "expect_column_values_to_be_in_set",
                "confidence": 0.9,
                "pattern": r"WHERE.*status.*NOT\s+IN",
                "note": "Status value validation - convert to value set check"
            },

            "date_range_check": {
                "expectation": "expect_column_values_to_be_between",
                "confidence": 0.8,
                "pattern": r"WHERE.*date.*BETWEEN|WHERE.*date.*>=.*AND.*date.*<=",
                "note": "Date range validation"
            },

            "months_between_calculation": {
                "expectation": "expect_column_pair_values_a_to_be_greater_than_b",
                "confidence": 0.75,
                "pattern": r"MONTHS_BETWEEN",
                "note": "Oracle date calculation - may need custom handling"
            }
        }

    def _apply_mapping_rules(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Apply rule-based mapping to determine GEX expectation type"""

        validation_type = analysis_result.get("validation_type", "").lower()
        sql_query = analysis_result.get("original_sql", "")

        # Direct mapping from validation type
        if validation_type in self.mapping_rules:
            rule = self.mapping_rules[validation_type]
            return {
                "expectation_type": rule["primary"],
                "mapping_confidence": rule["confidence"],
                "mapping_method": "direct_rule",
                "fallback_options": self._get_fallback_options(validation_type),
                "mapping_notes": f"Mapped {validation_type} using direct rule"
            }

        # Pattern-based mapping
        best_match = None
        best_confidence = 0.0

        for rule_name, rule_data in self.mapping_rules.items():
            patterns = rule_data.get("patterns", [])
            for pattern in patterns:
                if re.search(pattern, sql_query, re.IGNORECASE):
                    confidence = rule_data["confidence"] * 0.9  # Slight penalty for pattern matching
                    if confidence > best_confidence:
                        best_confidence = confidence
                        best_match = {
                            "expectation_type": rule_data["primary"],
                            "mapping_confidence": confidence,
                            "mapping_method": "pattern_matching",
                            "matched_pattern": pattern,
                            "rule_name": rule_name
                        }

        if best_match:
            best_match["fallback_options"] = self._get_fallback_options(best_match["rule_name"])
            best_match[
                "mapping_notes"] = f"Matched pattern '{best_match['matched_pattern']}' in {best_match['rule_name']} rule"
            return best_match

        # Default fallback
        return {
            "expectation_type": "expect_compound",
            "mapping_confidence": 0.3,
            "mapping_method": "fallback",
            "fallback_options": [],
            "mapping_notes": "No specific pattern matched - using compound expectation"
        }

    def _enhance_with_pattern_matching(self, mapping_result: Dict[str, Any], sql_query: str) -> Dict[str, Any]:
        """Apply specific pattern matchers to refine mapping"""

        for pattern_name, pattern_data in self.pattern_matchers.items():
            pattern = pattern_data["pattern"]
            if re.search(pattern, sql_query, re.IGNORECASE | re.MULTILINE):
                # Override with specific pattern match if confidence is higher
                if pattern_data["confidence"] > mapping_result["mapping_confidence"]:
                    mapping_result.update({
                        "expectation_type": pattern_data["expectation"],
                        "mapping_confidence": pattern_data["confidence"],
                        "mapping_method": "specific_pattern",
                        "matched_specific_pattern": pattern_name,
                        "mapping_notes": pattern_data["note"]
                    })
                    logger.info(f"Applied specific pattern override: {pattern_name}")
                break

        return mapping_result

    def _get_fallback_options(self, validation_type: str) -> List[str]:
        """Get fallback expectation options for validation type"""

        fallback_map = {
            "null_check": ["expect_column_values_to_not_be_null"],
            "uniqueness": ["expect_column_values_to_be_unique", "expect_unique_value_count_to_be_between"],
            "range_validation": ["expect_column_values_to_be_between", "expect_column_min_to_be_between",
                                 "expect_column_max_to_be_between"],
            "value_set": ["expect_column_values_to_be_in_set", "expect_column_values_to_match_like_pattern"],
            "row_count": ["expect_table_row_count_to_equal", "expect_table_row_count_to_be_between"],
            "pattern_matching": ["expect_column_values_to_match_like_pattern",
                                 "expect_column_values_to_not_match_like_pattern"],
            "statistical": ["expect_column_mean_to_be_between", "expect_column_median_to_be_between"],
            "aggregate": ["expect_column_min_to_be_between", "expect_column_max_to_be_between"],
            "pairwise": ["expect_column_pair_values_to_be_equal", "expect_column_pair_values_a_to_be_greater_than_b"]
        }

        return fallback_map.get(validation_type, ["expect_compound"])

    def _validate_mapping_result(self, mapping_result: Dict[str, Any], analysis_result: Dict[str, Any]) -> Dict[
        str, Any]:
        """Validate and adjust mapping result"""

        expectation_type = mapping_result["expectation_type"]

        # Check if expectation type is supported
        if not self._is_valid_expectation_type(expectation_type):
            logger.warning(f"Unsupported expectation type: {expectation_type}, falling back to compound")
            mapping_result["expectation_type"] = "expect_compound"
            mapping_result["mapping_confidence"] *= 0.5
            mapping_result["mapping_notes"] += " (Fallback: unsupported type)"

        # Adjust confidence based on complexity
        complexity_score = analysis_result.get("complexity_score", 0.5)
        if complexity_score > 0.8:
            mapping_result["mapping_confidence"] *= 0.8
            mapping_result["mapping_notes"] += " (Penalty: high complexity)"

        # Adjust confidence based on Oracle functions
        oracle_functions = analysis_result.get("oracle_functions", [])
        if len(oracle_functions) > 2:
            mapping_result["mapping_confidence"] *= 0.9
            mapping_result["mapping_notes"] += f" (Penalty: {len(oracle_functions)} Oracle functions)"

        return mapping_result

    def suggest_custom_expectation(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Suggest custom expectation approach for complex SQL"""

        return {
            "approach": "custom_expectation",
            "recommendation": "UnexpectedRowsExpectation",
            "reason": "Complex SQL logic requires custom validation approach",
            "original_sql": analysis_result.get("original_sql", ""),
            "confidence": 0.7,
            "implementation_notes": [
                "Use UnexpectedRowsExpectation with original SQL as validation query",
                "Expect zero rows returned (no data quality issues found)",
                "Preserve exact business logic from production SQL"
            ]
        }


# Global mapper instance
_mapper = None


def get_gex_mapper() -> GEXMapper:
    """Get singleton GEX mapper instance"""
    global _mapper
    if _mapper is None:
        _mapper = GEXMapper()
    return _mapper