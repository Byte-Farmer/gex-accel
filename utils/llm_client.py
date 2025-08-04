"""
LLM client for SQL analysis using LangChain and Anthropic Claude.
Handles all LLM interactions for understanding SQL business logic and intent.
"""

import json
import logging
from typing import Dict, Any, Optional, List
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ValidationPattern(BaseModel):
    """Individual validation pattern within a complex query"""
    pattern_id: str = Field(description="Unique identifier for this pattern")
    pattern_type: str = Field(description="Type of validation pattern")
    sql_fragment: str = Field(description="SQL fragment for this specific validation")
    columns_involved: List[str] = Field(description="Columns involved in this pattern")
    suggested_gex_type: str = Field(description="Recommended GEX expectation type")
    confidence_score: float = Field(description="Confidence in this pattern mapping")
    business_description: str = Field(description="Business meaning of this validation")
    extracted_parameters: Dict[str, Any] = Field(description="Parameters for this pattern")

class SQLAnalysisResult(BaseModel):
    """Structured result from SQL analysis"""
    validation_type: str = Field(description="Type of validation being performed")
    business_intent: str = Field(description="What business rule this SQL validates")
    columns_involved: List[str] = Field(description="List of column names referenced")
    conditions: Dict[str, Any] = Field(description="WHERE clause conditions and thresholds")
    oracle_functions: List[str] = Field(description="Oracle-specific functions used")
    complexity_score: float = Field(description="Complexity score from 0-1")
    suggested_gex_type: str = Field(description="Recommended GEX expectation type")
    confidence_score: float = Field(description="Confidence in conversion from 0-1")
    conversion_notes: str = Field(description="Notes about conversion approach")
    extracted_parameters: Dict[str, Any] = Field(description="Parameters for GEX expectation")

    # New fields for multi-pattern support
    is_compound: bool = Field(False, description="Whether query contains multiple validation patterns")
    patterns: List[ValidationPattern] = Field(default_factory=list, description="Individual validation patterns")
    split_confidence: float = Field(0.0, description="Confidence in splitting approach")
    split_recommendation: str = Field("single", description="Recommendation: single, split, or fallback")

class LLMClient:
    """Client for LLM interactions using Claude"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable must be set")

        self.llm = ChatAnthropic(
            model="claude-3-sonnet-20240229",
            anthropic_api_key=self.api_key,
            temperature=0.1,  # Low temperature for consistent analysis
            max_tokens=4000
        )

        self.parser = JsonOutputParser(pydantic_object=SQLAnalysisResult)

    def analyze_sql_query(self, sql_query: str, table_name: str, table_schema: Dict[str, Any],
                         enable_splitting: bool = False) -> SQLAnalysisResult:
        """
        Analyze SQL query to understand validation intent and extract parameters
        """

        if enable_splitting:
            return self._analyze_compound_query(sql_query, table_name, table_schema)
        else:
            return self._analyze_single_query(sql_query, table_name, table_schema)

    def _analyze_single_query(self, sql_query: str, table_name: str, table_schema: Dict[str, Any]) -> SQLAnalysisResult:
        """Original single-pattern analysis logic"""

        system_prompt = """You are an expert SQL analyst specializing in Oracle SQL data quality validation queries.
        Your job is to analyze production SQL queries and understand their business validation intent.
        
        You will receive:
        1. An Oracle SQL query used for data quality validation
        2. The table name being validated
        3. The complete table schema with column types and descriptions
        
        Analyze the SQL to understand:
        - What type of validation is being performed (null check, range validation, uniqueness, etc.)
        - The business intent behind this validation
        - All columns referenced in the query
        - Specific conditions, thresholds, and business rules
        - Oracle-specific functions used (NVL, SYSDATE, DECODE, etc.)
        - How complex this conversion would be
        
        Based on your analysis, recommend the most appropriate Great Expectations expectation type
        and extract the exact parameters needed to replicate this validation.
        
        IMPORTANT: 
        - Preserve exact numeric thresholds from WHERE clauses
        - Identify the core validation logic without changing it
        - Consider Oracle-specific date arithmetic and functions
        - If SQL finds problems (HAVING COUNT(*) > 1), the GEX should prevent those same problems
        - For queries that SELECT problem rows, convert to positive validation expectations
        
        Return your analysis as valid JSON matching the specified schema."""

        human_prompt = f"""
        TABLE: {table_name}
        
        SCHEMA:
        {json.dumps(table_schema, indent=2)}
        
        SQL QUERY TO ANALYZE:
        {sql_query}
        
        Analyze this query and return structured JSON with your findings.
        """

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt)
        ]

        try:
            response = self.llm.invoke(messages)
            result_dict = self.parser.parse(response.content)
            result = SQLAnalysisResult(**result_dict)

            logger.info(f"Successfully analyzed SQL query - Type: {result.validation_type}, Confidence: {result.confidence_score}")
            return result

        except Exception as e:
            logger.error(f"Error analyzing SQL query: {str(e)}")
            return SQLAnalysisResult(
                validation_type="unknown",
                business_intent="Could not determine business intent",
                columns_involved=[],
                conditions={},
                oracle_functions=[],
                complexity_score=1.0,
                suggested_gex_type="expect_compound",
                confidence_score=0.0,
                conversion_notes=f"Analysis failed: {str(e)}",
                extracted_parameters={}
            )

    def _analyze_compound_query(self, sql_query: str, table_name: str, table_schema: Dict[str, Any]) -> SQLAnalysisResult:
        """Enhanced analysis for compound queries that may need splitting"""

        system_prompt = """You are an expert SQL analyst specializing in complex Oracle SQL data quality validation queries.
        Your job is to analyze production SQL queries and determine if they contain multiple validation patterns
        that should be split into separate Great Expectations.
        
        COMPOUND QUERY ANALYSIS:
        Look for queries that combine multiple validation types with OR logic, such as:
        - Multiple business rule violations connected by OR
        - Different validation types (null checks + range checks + business rules)
        - Complex WHERE clauses that validate different data quality aspects
        
        For each distinct validation pattern you identify:
        1. Extract the specific SQL logic for that pattern
        2. Determine the appropriate GEX expectation type
        3. Extract parameters needed for that expectation
        4. Provide business description
        
        SPLITTING CRITERIA:
        Recommend splitting if:
        - Query has OR conditions with different validation types
        - Multiple unrelated business rules are combined
        - Each component would map to different GEX expectation types
        - Splitting would improve clarity and maintainability
        
        Do NOT split if:
        - All conditions are closely related (same validation type)
        - OR logic is part of a single business rule
        - Splitting would lose important relationships
        
        Return analysis indicating whether to split and individual patterns if applicable."""

        human_prompt = f"""
        TABLE: {table_name}
        
        SCHEMA:
        {json.dumps(table_schema, indent=2)}
        
        SQL QUERY TO ANALYZE:
        {sql_query}
        
        Analyze this query for compound validation patterns. Return structured JSON with:
        1. Overall analysis (validation_type, business_intent, etc.)
        2. Whether this should be split (is_compound, split_confidence, split_recommendation)
        3. Individual patterns if splitting is recommended
        """

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt)
        ]

        try:
            response = self.llm.invoke(messages)
            result_dict = self.parser.parse(response.content)
            result = SQLAnalysisResult(**result_dict)

            logger.info(f"Compound analysis complete - Split recommended: {result.is_compound}, Patterns: {len(result.patterns)}")
            return result

        except Exception as e:
            logger.error(f"Error in compound analysis: {str(e)}")
            # Fallback to single analysis
            return self._analyze_single_query(sql_query, table_name, table_schema)

    def validate_gex_equivalency(self, original_sql: str, gex_config: Dict[str, Any], table_schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that GEX configuration is functionally equivalent to original SQL
        """

        system_prompt = """You are validating that a Great Expectations configuration correctly replicates 
        the business logic of an original Oracle SQL validation query.
        
        Compare the original SQL validation logic with the generated GEX expectation to ensure they are
        functionally equivalent - that they would catch the same data quality issues.
        
        Return a JSON object with:
        - equivalent: boolean indicating if they are functionally equivalent
        - confidence: float from 0-1 indicating confidence in equivalency
        - differences: array of any differences found
        - recommendations: array of suggested improvements
        """

        human_prompt = f"""
        ORIGINAL SQL:
        {original_sql}
        
        GENERATED GEX CONFIG:
        {json.dumps(gex_config, indent=2)}
        
        TABLE SCHEMA:
        {json.dumps(table_schema, indent=2)}
        
        Validate equivalency and return JSON assessment.
        """

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt)
        ]

        try:
            response = self.llm.invoke(messages)
            return json.loads(response.content)
        except Exception as e:
            logger.error(f"Error validating equivalency: {str(e)}")
            return {
                "equivalent": False,
                "confidence": 0.0,
                "differences": [f"Validation failed: {str(e)}"],
                "recommendations": ["Manual review required"]
            }

    def extract_complex_parameters(self, sql_query: str, validation_type: str) -> Dict[str, Any]:
        """
        Extract specific parameters for complex SQL patterns
        """

        system_prompt = f"""Extract specific parameters from this Oracle SQL query for a {validation_type} validation.
        
        Focus on extracting:
        - Exact column names (preserve case and spelling)
        - Numeric thresholds and ranges
        - String values and patterns
        - Date calculations and ranges
        - Conditional logic values
        - List values for IN clauses
        
        Return clean parameters ready for GEX template population.
        """

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"SQL: {sql_query}")
        ]

        try:
            response = self.llm.invoke(messages)
            return json.loads(response.content)
        except Exception as e:
            logger.error(f"Error extracting parameters: {str(e)}")
            return {}

# Global instance
_llm_client = None

def get_llm_client() -> LLMClient:
    """Get singleton LLM client instance"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client