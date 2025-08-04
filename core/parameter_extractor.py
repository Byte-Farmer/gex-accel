"""
Parameter extractor module for extracting specific values, thresholds, and conditions
from SQL queries to populate GEX expectation templates.
"""

import re
import logging
from typing import Dict, Any, List,  Union

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ParameterExtractor:
    """Extracts parameters from SQL analysis results for GEX template population"""

    def __init__(self):
        self.extraction_patterns = self._initialize_extraction_patterns()

    def extract_parameters(self, analysis_result: Dict[str, Any], expectation_type: str) -> Dict[str, Any]:
        """
        Main entry point for parameter extraction
        Returns dictionary of parameters ready for GEX template population
        """

        sql_query = analysis_result.get("original_sql", "")
        columns_involved = analysis_result.get("columns_involved", [])
        conditions = analysis_result.get("conditions", {})
        extracted_params = analysis_result.get("extracted_parameters", {})

        # Start with LLM-extracted parameters
        parameters = extracted_params.copy()

        # Apply expectation-specific extraction
        specific_params = self._extract_by_expectation_type(
            expectation_type, sql_query, columns_involved, conditions
        )
        parameters.update(specific_params)

        # Extract common parameters
        common_params = self._extract_common_parameters(sql_query, columns_involved)
        parameters.update(common_params)

        # Clean and validate parameters
        parameters = self._clean_parameters(parameters)

        # Add metadata parameters
        parameters.update({
            "original_sql": sql_query,
            "confidence_score": analysis_result.get("confidence_score", 0.8),
            "conversion_notes": analysis_result.get("conversion_notes", "")
        })

        logger.info(f"Extracted {len(parameters)} parameters for {expectation_type}")

        return parameters

    def _initialize_extraction_patterns(self) -> Dict[str, List[str]]:
        """Initialize regex patterns for parameter extraction"""

        return {
            "numeric_values": [
                r">=?\s*([+-]?\d+\.?\d*)",
                r"<=?\s*([+-]?\d+\.?\d*)",
                r"=\s*([+-]?\d+\.?\d*)",
                r"BETWEEN\s+([+-]?\d+\.?\d*)\s+AND\s+([+-]?\d+\.?\d*)"
            ],
            "column_names": [
                r"SELECT\s+([\w,\s]+)\s+FROM",
                r"WHERE\s+([\w\.]+)\s*[><=]",
                r"GROUP\s+BY\s+([\w,\s\.]+)",
                r"ORDER\s+BY\s+([\w,\s\.]+)"
            ],
            "string_values": [
                r"IN\s*\(\s*([^)]+)\s*\)",
                r"=\s*'([^']+)'",
                r"LIKE\s*'([^']+)'"
            ],
            "date_values": [
                r"DATE\s*'([^']+)'",
                r"TO_DATE\s*\(\s*'([^']+)'",
                r"SYSDATE\s*([+-])\s*(\d+)"
            ],
            "count_thresholds": [
                r"COUNT\s*\(\s*\*\s*\)\s*([><=]+)\s*(\d+)",
                r"HAVING\s+COUNT\s*\(\s*\*\s*\)\s*([><=]+)\s*(\d+)"
            ]
        }

    def _extract_by_expectation_type(self, expectation_type: str, sql_query: str,
                                     columns: List[str], conditions: Dict[str, Any]) -> Dict[str, Any]:
        """Extract parameters specific to each expectation type"""

        extractors = {
            "expect_column_values_to_not_be_null": self._extract_null_check_params,
            "expect_column_values_to_be_unique": self._extract_uniqueness_params,
            "expect_column_values_to_be_between": self._extract_range_params,
            "expect_column_values_to_be_in_set": self._extract_value_set_params,
            "expect_column_values_to_match_like_pattern": self._extract_pattern_params,
            "expect_column_values_to_not_match_like_pattern": self._extract_pattern_params,
            "expect_table_row_count_to_equal": self._extract_row_count_params,
            "expect_table_row_count_to_be_between": self._extract_row_count_range_params,
            "expect_column_min_to_be_between": self._extract_aggregate_params,
            "expect_column_max_to_be_between": self._extract_aggregate_params,
            "expect_column_mean_to_be_between": self._extract_aggregate_params,
            "expect_column_median_to_be_between": self._extract_aggregate_params,
            "expect_column_pair_values_to_be_equal": self._extract_pairwise_params,
            "expect_column_pair_values_a_to_be_greater_than_b": self._extract_pairwise_params,
            "expect_unique_value_count_to_be_between": self._extract_unique_count_params
        }

        extractor = extractors.get(expectation_type, self._extract_default_params)
        return extractor(sql_query, columns, conditions)

    def _extract_null_check_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[
        str, Any]:
        """Extract parameters for null check expectations"""

        # Find column being checked for nulls
        null_pattern = r"(\w+)\s+IS\s+(NOT\s+)?NULL"
        matches = re.findall(null_pattern, sql_query, re.IGNORECASE)

        if matches:
            column_name = matches[0][0]
            return {"column_name": column_name}

        # Fallback to first column in list
        if columns:
            return {"column_name": columns[0]}

        return {}

    def _extract_uniqueness_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[
        str, Any]:
        """Extract parameters for uniqueness expectations"""

        # Extract column from GROUP BY clause
        group_by_pattern = r"GROUP\s+BY\s+([\w\.]+)"
        match = re.search(group_by_pattern, sql_query, re.IGNORECASE)

        if match:
            column_name = match.group(1).strip()
            return {"column_name": column_name}

        # Fallback to first column
        if columns:
            return {"column_name": columns[0]}

        return {}

    def _extract_range_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[str, Any]:
        """Extract parameters for range validation expectations"""

        params = {}

        # Extract BETWEEN values
        between_pattern = r"(\w+)\s+BETWEEN\s+([+-]?\d+\.?\d*)\s+AND\s+([+-]?\d+\.?\d*)"
        match = re.search(between_pattern, sql_query, re.IGNORECASE)

        if match:
            params["column_name"] = match.group(1)
            params["min_value"] = self._convert_numeric(match.group(2))
            params["max_value"] = self._convert_numeric(match.group(3))
            return params

        # Extract >= and <= conditions
        column_name = columns[0] if columns else "unknown_column"

        # Find min value (>= or >)
        min_pattern = r"(\w+)\s*>=?\s*([+-]?\d+\.?\d*)"
        min_match = re.search(min_pattern, sql_query, re.IGNORECASE)
        if min_match:
            params["column_name"] = min_match.group(1)
            params["min_value"] = self._convert_numeric(min_match.group(2))

        # Find max value (<= or <)
        max_pattern = r"(\w+)\s*<=?\s*([+-]?\d+\.?\d*)"
        max_match = re.search(max_pattern, sql_query, re.IGNORECASE)
        if max_match:
            params["column_name"] = max_match.group(1)
            params["max_value"] = self._convert_numeric(max_match.group(2))

        # Set default column if not found
        if "column_name" not in params:
            params["column_name"] = column_name

        return params

    def _extract_value_set_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[
        str, Any]:
        """Extract parameters for value set expectations"""

        # Extract IN clause values
        in_pattern = r"(\w+)\s+(?:NOT\s+)?IN\s*\(\s*([^)]+)\s*\)"
        match = re.search(in_pattern, sql_query, re.IGNORECASE)

        if match:
            column_name = match.group(1)
            values_str = match.group(2)

            # Parse values (handle both quoted and unquoted)
            value_set = []
            for value in values_str.split(','):
                value = value.strip().strip("'\"")
                if value:
                    value_set.append(value)

            return {
                "column_name": column_name,
                "value_set": value_set
            }

        return {"column_name": columns[0] if columns else "unknown_column"}

    def _extract_pattern_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[str, Any]:
        """Extract parameters for pattern matching expectations"""

        # Extract LIKE pattern
        like_pattern = r"(\w+)\s+(?:NOT\s+)?LIKE\s*'([^']+)'"
        match = re.search(like_pattern, sql_query, re.IGNORECASE)

        if match:
            column_name = match.group(1)
            pattern = match.group(2)
            return {
                "column_name": column_name,
                "pattern": pattern
            }

        # Extract REGEXP_LIKE pattern
        regexp_pattern = r"REGEXP_LIKE\s*\(\s*(\w+)\s*,\s*'([^']+)'"
        match = re.search(regexp_pattern, sql_query, re.IGNORECASE)

        if match:
            column_name = match.group(1)
            pattern = match.group(2)
            return {
                "column_name": column_name,
                "pattern": pattern
            }

        return {"column_name": columns[0] if columns else "unknown_column"}

    def _extract_row_count_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[
        str, Any]:
        """Extract parameters for row count expectations"""

        # Look for specific count values in conditions
        count_pattern = r"COUNT\s*\(\s*\*\s*\)\s*[>=<]+\s*(\d+)"
        match = re.search(count_pattern, sql_query, re.IGNORECASE)

        if match:
            return {"row_count": int(match.group(1))}

        # Default to requiring at least 1 row
        return {"row_count": 1}

    def _extract_row_count_range_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[
        str, Any]:
        """Extract parameters for row count range expectations"""

        params = {}

        # Extract min count
        min_pattern = r"COUNT\s*\(\s*\*\s*\)\s*>=?\s*(\d+)"
        min_match = re.search(min_pattern, sql_query, re.IGNORECASE)
        if min_match:
            params["min_value"] = int(min_match.group(1))

        # Extract max count
        max_pattern = r"COUNT\s*\(\s*\*\s*\)\s*<=?\s*(\d+)"
        max_match = re.search(max_pattern, sql_query, re.IGNORECASE)
        if max_match:
            params["max_value"] = int(max_match.group(1))

        return params

    def _extract_aggregate_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[
        str, Any]:
        """Extract parameters for aggregate function expectations"""

        # Find aggregate function and column
        agg_pattern = r"(MIN|MAX|AVG|SUM)\s*\(\s*(\w+)\s*\)"
        match = re.search(agg_pattern, sql_query, re.IGNORECASE)

        column_name = match.group(2) if match else (columns[0] if columns else "unknown_column")

        # Extract range values (similar to range params)
        params = {"column_name": column_name}

        # Find min/max values from WHERE or HAVING clauses
        min_pattern = r">=?\s*([+-]?\d+\.?\d*)"
        max_pattern = r"<=?\s*([+-]?\d+\.?\d*)"

        min_match = re.search(min_pattern, sql_query, re.IGNORECASE)
        max_match = re.search(max_pattern, sql_query, re.IGNORECASE)

        if min_match:
            params["min_value"] = self._convert_numeric(min_match.group(1))
        if max_match:
            params["max_value"] = self._convert_numeric(max_match.group(1))

        return params

    def _extract_pairwise_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[
        str, Any]:
        """Extract parameters for pairwise column expectations"""

        # Look for column comparisons
        comparison_pattern = r"(\w+)\s*([><=]+)\s*(\w+)"
        match = re.search(comparison_pattern, sql_query, re.IGNORECASE)

        if match and len(columns) >= 2:
            return {
                "column_a": match.group(1),
                "column_b": match.group(3)
            }

        # Fallback to first two columns
        if len(columns) >= 2:
            return {
                "column_a": columns[0],
                "column_b": columns[1]
            }

        return {}

    def _extract_unique_count_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[
        str, Any]:
        """Extract parameters for unique count expectations"""

        column_name = columns[0] if columns else "unknown_column"

        # Extract count thresholds
        params = {"column_name": column_name}

        count_pattern = r"COUNT\s*\(\s*DISTINCT\s+(\w+)\s*\)\s*([><=]+)\s*(\d+)"
        match = re.search(count_pattern, sql_query, re.IGNORECASE)

        if match:
            params["column_name"] = match.group(1)
            operator = match.group(2)
            value = int(match.group(3))

            if ">=" in operator:
                params["min_value"] = value
            elif "<=" in operator:
                params["max_value"] = value

        return params

    def _extract_default_params(self, sql_query: str, columns: List[str], conditions: Dict[str, Any]) -> Dict[str, Any]:
        """Default parameter extraction for unsupported expectation types"""

        return {
            "column_name": columns[0] if columns else "unknown_column",
            "sql_query": sql_query
        }

    def _extract_common_parameters(self, sql_query: str, columns: List[str]) -> Dict[str, Any]:
        """Extract common parameters that apply to multiple expectation types"""

        params = {}

        # Extract table name from FROM clause
        table_pattern = r"FROM\s+([\w\.]+)"
        match = re.search(table_pattern, sql_query, re.IGNORECASE)
        if match:
            params["table_name"] = match.group(1)

        # Extract WHERE conditions for metadata
        where_pattern = r"WHERE\s+(.+?)(?:GROUP|HAVING|ORDER|$)"
        match = re.search(where_pattern, sql_query, re.IGNORECASE | re.DOTALL)
        if match:
            params["where_conditions"] = match.group(1).strip()

        return params

    def _convert_numeric(self, value_str: str) -> Union[int, float]:
        """Convert string to appropriate numeric type"""
        try:
            if '.' in value_str:
                return float(value_str)
            else:
                return int(value_str)
        except ValueError:
            return value_str  # Return as string if conversion fails

    def _clean_parameters(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and validate extracted parameters"""

        cleaned = {}

        for key, value in parameters.items():
            # Remove None values
            if value is None:
                continue

            # Clean string values
            if isinstance(value, str):
                value = value.strip()
                if not value:
                    continue

            # Clean column names
            if "column" in key.lower() and isinstance(value, str):
                value = value.replace('"', '').replace("'", "").strip()

            cleaned[key] = value

        return cleaned


# Global extractor instance
_extractor = None


def get_parameter_extractor() -> ParameterExtractor:
    """Get singleton parameter extractor instance"""
    global _extractor
    if _extractor is None:
        _extractor = ParameterExtractor()
    return _extractor