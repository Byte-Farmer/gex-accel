"""
GEX generator module for creating final Great Expectations configurations.
Combines analysis results, mapping decisions, and extracted parameters into complete GEX JSON.
"""

import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from templates.gex_templates import populate_template, validate_template_parameters
from schemas.table_definitions import get_table_schema

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GEXGenerator:
    """Generates complete Great Expectations configurations from SQL analysis"""

    def __init__(self):
        self.generation_metadata = {
            "generated_by": "SQL to GEX Converter",
            "version": "1.0.0",
            "generation_timestamp": None
        }

    def generate_gex_config(self, analysis_result: Dict[str, Any],
                            mapping_result: Dict[str, Any],
                            parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main entry point for GEX configuration generation
        Returns complete GEX expectation configuration
        """

        expectation_type = mapping_result["expectation_type"]

        # Validate parameters for expectation type
        validation_errors = self._validate_parameters(expectation_type, parameters)
        if validation_errors:
            logger.warning(f"Parameter validation issues: {validation_errors}")

        # Generate base configuration
        gex_config = self._generate_base_config(expectation_type, parameters)

        # Add business context metadata
        gex_config = self._add_business_metadata(gex_config, analysis_result, mapping_result)

        # Add conversion metadata
        gex_config = self._add_conversion_metadata(gex_config, analysis_result, mapping_result, parameters)

        # Add table context
        gex_config = self._add_table_context(gex_config, parameters)

        # Validate final configuration
        gex_config = self._validate_and_clean_config(gex_config)

        logger.info(f"Generated {expectation_type} configuration with {len(gex_config.get('kwargs', {}))} parameters")

        return gex_config

    def generate_batch_configs(self, conversion_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate multiple GEX configurations from batch conversion results"""

        batch_configs = []

        for i, result in enumerate(conversion_results):
            try:
                analysis_result = result["analysis"]
                mapping_result = result["mapping"]
                parameters = result["parameters"]

                config = self.generate_gex_config(analysis_result, mapping_result, parameters)
                config["batch_index"] = i
                batch_configs.append(config)

            except Exception as e:
                logger.error(f"Failed to generate config for batch item {i}: {str(e)}")
                # Add error placeholder
                batch_configs.append({
                    "batch_index": i,
                    "error": str(e),
                    "original_sql": result.get("analysis", {}).get("original_sql", "")
                })

        return batch_configs

    def _generate_base_config(self, expectation_type: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate base GEX configuration using template"""

        try:
            # Populate template with parameters
            config = populate_template(expectation_type, parameters)

            # Add generation timestamp
            self.generation_metadata["generation_timestamp"] = datetime.now().isoformat()

            return config

        except Exception as e:
            logger.error(f"Failed to generate base config: {str(e)}")

            # Return fallback configuration
            return {
                "expectation_type": expectation_type,
                "kwargs": parameters,
                "meta": {
                    "notes": {
                        "format": "markdown",
                        "content": f"Failed to generate proper config: {str(e)}"
                    },
                    "generation_error": str(e)
                }
            }

    def _add_business_metadata(self, config: Dict[str, Any],
                               analysis_result: Dict[str, Any],
                               mapping_result: Dict[str, Any]) -> Dict[str, Any]:
        """Add business context and intent to configuration metadata"""

        business_intent = analysis_result.get("business_intent", "")
        validation_type = analysis_result.get("validation_type", "")

        # Update notes with business context
        if "meta" not in config:
            config["meta"] = {}
        if "notes" not in config["meta"]:
            config["meta"]["notes"] = {"format": "markdown", "content": ""}

        business_notes = f"""
## Business Validation Purpose
{business_intent}

## Validation Type
{validation_type}

## Original Business Logic
{analysis_result.get("original_sql", "")}
"""

        config["meta"]["notes"]["content"] = business_notes.strip()

        # Add business metadata fields
        config["meta"].update({
            "business_intent": business_intent,
            "validation_type": validation_type,
            "business_criticality": self._assess_business_criticality(analysis_result),
            "data_quality_domain": self._identify_data_quality_domain(analysis_result)
        })

        return config

    def _add_conversion_metadata(self, config: Dict[str, Any],
                                 analysis_result: Dict[str, Any],
                                 mapping_result: Dict[str, Any],
                                 parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Add conversion process metadata"""

        if "meta" not in config:
            config["meta"] = {}

        config["meta"].update({
            "conversion_info": {
                "original_sql": analysis_result.get("original_sql", ""),
                "sql_analysis_confidence": analysis_result.get("confidence_score", 0.0),
                "mapping_confidence": mapping_result.get("mapping_confidence", 0.0),
                "mapping_method": mapping_result.get("mapping_method", "unknown"),
                "conversion_notes": analysis_result.get("conversion_notes", ""),
                "complexity_score": analysis_result.get("complexity_score", 0.0),
                "oracle_functions_used": analysis_result.get("oracle_functions", []),
                "parameter_extraction_method": "automated"
            },
            "generation_metadata": self.generation_metadata.copy()
        })

        # Add overall confidence score
        overall_confidence = self._calculate_overall_confidence(analysis_result, mapping_result)
        config["meta"]["overall_confidence"] = overall_confidence

        return config

    def _add_table_context(self, config: Dict[str, Any], parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Add table schema context to configuration"""

        table_name = parameters.get("table_name", "")
        if not table_name:
            return config

        table_schema = get_table_schema(table_name)
        if not table_schema:
            return config

        # Add table context to metadata
        if "meta" not in config:
            config["meta"] = {}

        config["meta"]["table_context"] = {
            "table_name": table_schema.name,
            "total_columns": len(table_schema.columns),
            "column_descriptions": {}
        }

        # Add descriptions for columns used in expectation
        column_name = parameters.get("column_name", "")
        if column_name:
            column_def = table_schema.get_column(column_name)
            if column_def:
                config["meta"]["table_context"]["column_descriptions"][column_name] = {
                    "data_type": column_def.data_type,
                    "description": column_def.description,
                    "nullable": column_def.nullable
                }

        # Handle pairwise columns
        for col_key in ["column_a", "column_b"]:
            col_name = parameters.get(col_key, "")
            if col_name:
                column_def = table_schema.get_column(col_name)
                if column_def:
                    config["meta"]["table_context"]["column_descriptions"][col_name] = {
                        "data_type": column_def.data_type,
                        "description": column_def.description,
                        "nullable": column_def.nullable
                    }

        return config

    def _validate_parameters(self, expectation_type: str, parameters: Dict[str, Any]) -> List[str]:
        """Validate parameters for expectation type"""

        try:
            return validate_template_parameters(expectation_type, parameters)
        except Exception as e:
            logger.warning(f"Parameter validation failed: {str(e)}")
            return [str(e)]

    def _validate_and_clean_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean final configuration"""

        # Ensure required fields exist
        if "expectation_type" not in config:
            config["expectation_type"] = "unknown"

        if "kwargs" not in config:
            config["kwargs"] = {}

        if "meta" not in config:
            config["meta"] = {}

        # Clean kwargs of None values
        config["kwargs"] = {k: v for k, v in config["kwargs"].items() if v is not None}

        # Ensure JSON serializable
        config = self._make_json_serializable(config)

        return config

    def _make_json_serializable(self, obj: Any) -> Any:
        """Ensure object is JSON serializable"""

        if isinstance(obj, dict):
            return {k: self._make_json_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._make_json_serializable(item) for item in obj]
        elif isinstance(obj, (datetime,)):
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):
            return self._make_json_serializable(obj.__dict__)
        else:
            return obj

    def _assess_business_criticality(self, analysis_result: Dict[str, Any]) -> str:
        """Assess business criticality of validation"""

        validation_type = analysis_result.get("validation_type", "").lower()
        business_intent = analysis_result.get("business_intent", "").lower()

        # High criticality patterns
        high_patterns = ["primary key", "unique", "not null", "mandatory", "required", "critical"]
        medium_patterns = ["balance", "amount", "date", "status", "range"]

        if any(pattern in validation_type or pattern in business_intent for pattern in high_patterns):
            return "high"
        elif any(pattern in validation_type or pattern in business_intent for pattern in medium_patterns):
            return "medium"
        else:
            return "low"

    def _identify_data_quality_domain(self, analysis_result: Dict[str, Any]) -> str:
        """Identify data quality domain"""

        validation_type = analysis_result.get("validation_type", "").lower()

        domain_mapping = {
            "null": "completeness",
            "unique": "uniqueness",
            "range": "validity",
            "pattern": "validity",
            "value_set": "validity",
            "count": "completeness",
            "statistical": "accuracy",
            "aggregate": "accuracy",
            "pairwise": "consistency"
        }

        for pattern, domain in domain_mapping.items():
            if pattern in validation_type:
                return domain

        return "general"

    def _calculate_overall_confidence(self, analysis_result: Dict[str, Any], mapping_result: Dict[str, Any]) -> float:
        """Calculate overall confidence in conversion"""

        sql_confidence = analysis_result.get("confidence_score", 0.0)
        mapping_confidence = mapping_result.get("mapping_confidence", 0.0)
        complexity_penalty = analysis_result.get("complexity_score", 0.0) * 0.2

        # Weighted average with complexity penalty
        overall = (sql_confidence * 0.4 + mapping_confidence * 0.6) - complexity_penalty

        return max(0.0, min(1.0, overall))

    def create_expectation_suite(self, gex_configs: List[Dict[str, Any]],
                                 suite_name: str, table_name: str) -> Dict[str, Any]:
        """Create complete Great Expectations suite from individual configurations"""

        suite = {
            "expectation_suite_name": suite_name,
            "data_asset_type": "Dataset",
            "meta": {
                "great_expectations_version": "0.15.0",
                "notes": {
                    "format": "markdown",
                    "content": f"Auto-generated expectation suite for {table_name} from SQL validations"
                },
                "generation_info": {
                    "generated_by": "SQL to GEX Converter",
                    "generation_timestamp": datetime.now().isoformat(),
                    "source_table": table_name,
                    "total_expectations": len(gex_configs)
                }
            },
            "expectations": gex_configs
        }

        return suite

    def export_to_json(self, config: Dict[str, Any], file_path: Optional[str] = None) -> str:
        """Export configuration to JSON format"""

        json_str = json.dumps(config, indent=2, ensure_ascii=False)

        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(json_str)
            logger.info(f"Exported configuration to {file_path}")

        return json_str


# Global generator instance
_generator = None


def get_gex_generator() -> GEXGenerator:
    """Get singleton GEX generator instance"""
    global _generator
    if _generator is None:
        _generator = GEXGenerator()
    return _generator