"""
SQL analyzer module for parsing and understanding Oracle SQL data quality queries.
Uses sqlparse for basic structure and LLM for semantic understanding.
"""

import re
import logging
from typing import Dict, Any, List, Optional, Tuple
import sqlparse
from sqlparse.sql import IdentifierList, Identifier, Token
from sqlparse.tokens import Keyword, Name

from utils.llm_client import get_llm_client, SQLAnalysisResult
from schemas.table_definitions import get_table_schema

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SQLAnalyzer:
    """Analyzes Oracle SQL queries to understand validation intent and business logic"""

    def __init__(self):
        self.llm_client = get_llm_client()

    def analyze_query(self, sql_query: str, table_name: str) -> Dict[str, Any]:
        """
        Main entry point for SQL analysis
        Returns structured analysis with validation type, intent, and parameters
        """

        # Clean and validate input
        sql_query = self._clean_sql(sql_query)

        # Get table schema
        table_schema = get_table_schema(table_name)
        if not table_schema:
            raise ValueError(f"Unknown table: {table_name}")

        # Basic SQL parsing for structure
        basic_analysis = self._parse_sql_structure(sql_query)

        # LLM-powered semantic analysis
        llm_result = self._analyze_with_llm(sql_query, table_name, table_schema)

        # Combine results
        return self._combine_analysis_results(basic_analysis, llm_result, sql_query)

    def _clean_sql(self, sql_query: str) -> str:
        """Clean and normalize SQL query"""
        # Remove extra whitespace
        sql_query = ' '.join(sql_query.split())

        # Remove semicolons at end
        sql_query = sql_query.rstrip(';')

        # Normalize to uppercase keywords (for pattern matching)
        formatted = sqlparse.format(sql_query, keyword_case='upper', strip_comments=True)

        return formatted

    def _parse_sql_structure(self, sql_query: str) -> Dict[str, Any]:
        """Use sqlparse to extract basic SQL structure"""

        try:
            parsed = sqlparse.parse(sql_query)[0]

            analysis = {
                "statement_type": self._get_statement_type(parsed),
                "tables": self._extract_tables(parsed),
                "columns": self._extract_columns(parsed),
                "where_clause": self._extract_where_clause(parsed),
                "having_clause": self._extract_having_clause(parsed),
                "group_by": self._extract_group_by(parsed),
                "aggregations": self._extract_aggregations(parsed),
                "oracle_functions": self._extract_oracle_functions(sql_query)
            }

            return analysis

        except Exception as e:
            logger.warning(f"SQL parsing failed: {str(e)}")
            return {
                "statement_type": "unknown",
                "tables": [],
                "columns": [],
                "where_clause": "",
                "having_clause": "",
                "group_by": [],
                "aggregations": [],
                "oracle_functions": []
            }

    def _get_statement_type(self, parsed) -> str:
        """Determine SQL statement type"""
        for token in parsed.tokens:
            if token.ttype is Keyword and token.value.upper() == 'SELECT':
                return "SELECT"
        return "unknown"

    def _extract_tables(self, parsed) -> List[str]:
        """Extract table names from FROM clause"""
        tables = []
        from_seen = False

        for token in parsed.flatten():
            if from_seen and token.ttype is Name:
                tables.append(token.value)
            if token.ttype is Keyword and token.value.upper() == 'FROM':
                from_seen = True
            elif token.ttype is Keyword and token.value.upper() in ['WHERE', 'GROUP', 'HAVING', 'ORDER']:
                from_seen = False

        return tables

    def _extract_columns(self, parsed) -> List[str]:
        """Extract column names from SELECT clause"""
        columns = []
        select_seen = False
        from_seen = False

        for token in parsed.flatten():
            if token.ttype is Keyword and token.value.upper() == 'SELECT':
                select_seen = True
                continue
            elif token.ttype is Keyword and token.value.upper() == 'FROM':
                from_seen = True
                select_seen = False
                continue

            if select_seen and not from_seen:
                if token.ttype is Name:
                    columns.append(token.value)

        return columns

    def _extract_where_clause(self, parsed) -> str:
        """Extract WHERE clause content"""
        where_content = ""
        where_seen = False

        for token in parsed.flatten():
            if token.ttype is Keyword and token.value.upper() == 'WHERE':
                where_seen = True
                continue
            elif token.ttype is Keyword and token.value.upper() in ['GROUP', 'HAVING', 'ORDER', 'LIMIT']:
                where_seen = False
                break

            if where_seen:
                where_content += token.value + " "

        return where_content.strip()

    def _extract_having_clause(self, parsed) -> str:
        """Extract HAVING clause content"""
        having_content = ""
        having_seen = False

        for token in parsed.flatten():
            if token.ttype is Keyword and token.value.upper() == 'HAVING':
                having_seen = True
                continue
            elif token.ttype is Keyword and token.value.upper() in ['ORDER', 'LIMIT']:
                having_seen = False
                break

            if having_seen:
                having_content += token.value + " "

        return having_content.strip()

    def _extract_group_by(self, parsed) -> List[str]:
        """Extract GROUP BY columns"""
        group_columns = []
        group_seen = False

        for token in parsed.flatten():
            if token.ttype is Keyword and token.value.upper() == 'GROUP':
                group_seen = True
                continue
            elif token.ttype is Keyword and token.value.upper() in ['HAVING', 'ORDER', 'LIMIT']:
                group_seen = False
                break

            if group_seen and token.ttype is Name:
                group_columns.append(token.value)

        return group_columns

    def _extract_aggregations(self, parsed) -> List[str]:
        """Extract aggregation functions used"""
        sql_text = str(parsed)
        aggregations = []

        # Common aggregation patterns
        agg_patterns = [
            r'\bCOUNT\s*\(',
            r'\bSUM\s*\(',
            r'\bAVG\s*\(',
            r'\bMIN\s*\(',
            r'\bMAX\s*\(',
            r'\bSTDDEV\s*\(',
            r'\bVARIANCE\s*\('
        ]

        for pattern in agg_patterns:
            matches = re.findall(pattern, sql_text, re.IGNORECASE)
            for match in matches:
                func_name = match.replace('(', '').strip()
                if func_name.upper() not in aggregations:
                    aggregations.append(func_name.upper())

        return aggregations

    def _extract_oracle_functions(self, sql_query: str) -> List[str]:
        """Extract Oracle-specific functions"""
        oracle_functions = []

        # Oracle function patterns
        oracle_patterns = [
            r'\bNVL\s*\(',
            r'\bNVL2\s*\(',
            r'\bDECODE\s*\(',
            r'\bCASE\s+WHEN',
            r'\bSYSDATE\b',
            r'\bTRUNC\s*\(',
            r'\bROUND\s*\(',
            r'\bMONTHS_BETWEEN\s*\(',
            r'\bADD_MONTHS\s*\(',
            r'\bTO_DATE\s*\(',
            r'\bTO_CHAR\s*\(',
            r'\bTO_NUMBER\s*\(',
            r'\bREGEXP_LIKE\s*\(',
            r'\bROW_NUMBER\s*\(',
            r'\bRANK\s*\(',
            r'\bDENSE_RANK\s*\('
        ]

        for pattern in oracle_patterns:
            matches = re.findall(pattern, sql_query, re.IGNORECASE)
            for match in matches:
                func_name = match.replace('(', '').strip()
                if func_name.upper() not in oracle_functions:
                    oracle_functions.append(func_name.upper())

        return oracle_functions

    def _analyze_with_llm(self, sql_query: str, table_name: str, table_schema) -> SQLAnalysisResult:
        """Use LLM to understand business logic and validation intent"""

        # Convert table schema to dict for LLM
        schema_dict = {
            "table_name": table_schema.name,
            "columns": [
                {
                    "name": col.name,
                    "type": col.data_type,
                    "description": col.description,
                    "nullable": col.nullable
                }
                for col in table_schema.columns
            ]
        }

        return self.llm_client.analyze_sql_query(sql_query, table_name, schema_dict)

    def _combine_analysis_results(self, basic_analysis: Dict[str, Any], llm_result: SQLAnalysisResult,
                                  original_sql: str) -> Dict[str, Any]:
        """Combine structural parsing with LLM semantic analysis"""

        return {
            # Basic structure info
            "statement_type": basic_analysis["statement_type"],
            "tables": basic_analysis["tables"],
            "parsed_columns": basic_analysis["columns"],
            "where_clause": basic_analysis["where_clause"],
            "having_clause": basic_analysis["having_clause"],
            "group_by": basic_analysis["group_by"],
            "aggregations": basic_analysis["aggregations"],
            "oracle_functions": basic_analysis["oracle_functions"],

            # LLM semantic analysis
            "validation_type": llm_result.validation_type,
            "business_intent": llm_result.business_intent,
            "columns_involved": llm_result.columns_involved,
            "conditions": llm_result.conditions,
            "complexity_score": llm_result.complexity_score,
            "suggested_gex_type": llm_result.suggested_gex_type,
            "confidence_score": llm_result.confidence_score,
            "conversion_notes": llm_result.conversion_notes,
            "extracted_parameters": llm_result.extracted_parameters,

            # Metadata
            "original_sql": original_sql
        }

    def score_conversion_confidence(self, analysis_result: Dict[str, Any]) -> float:
        """Score confidence level for SQL to GEX conversion"""

        confidence_factors = []

        # Factor 1: LLM confidence
        confidence_factors.append(analysis_result.get("confidence_score", 0.0))

        # Factor 2: Complexity penalty
        complexity = analysis_result.get("complexity_score", 1.0)
        complexity_confidence = max(0.0, 1.0 - complexity)
        confidence_factors.append(complexity_confidence)

        # Factor 3: Oracle function penalty
        oracle_functions = analysis_result.get("oracle_functions", [])
        oracle_penalty = len(oracle_functions) * 0.1
        oracle_confidence = max(0.0, 1.0 - oracle_penalty)
        confidence_factors.append(oracle_confidence)

        # Factor 4: Known pattern bonus
        known_patterns = ["uniqueness", "null_check", "range_validation", "row_count"]
        validation_type = analysis_result.get("validation_type", "").lower()
        pattern_bonus = 0.2 if any(pattern in validation_type for pattern in known_patterns) else 0.0

        # Calculate weighted average
        base_confidence = sum(confidence_factors) / len(confidence_factors)
        final_confidence = min(1.0, base_confidence + pattern_bonus)

        return round(final_confidence, 2)


# Global analyzer instance
_analyzer = None


def get_sql_analyzer() -> SQLAnalyzer:
    """Get singleton SQL analyzer instance"""
    global _analyzer
    if _analyzer is None:
        _analyzer = SQLAnalyzer()
    return _analyzer