"""
Main orchestration script for SQL to GEX conversion system.
Provides command-line interface and programmatic access to conversion functionality.
"""

import json
import logging
import sys
import argparse
from typing import Dict, Any, List, Optional
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from core.sql_analyzer import get_sql_analyzer
from core.gex_mapper import get_gex_mapper
from core.parameter_extractor import get_parameter_extractor
from core.gex_generator import get_gex_generator
from schemas.table_definitions import get_all_table_names, validate_table_exists

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SQLToGEXConverter:
    """Main converter class that orchestrates the conversion process"""

    def __init__(self):
        self.sql_analyzer = get_sql_analyzer()
        self.gex_mapper = get_gex_mapper()
        self.parameter_extractor = get_parameter_extractor()
        self.gex_generator = get_gex_generator()

    def convert_single_query(self, sql_query: str, table_name: str, enable_splitting: bool = False) -> Dict[str, Any]:
        """
        Convert a single SQL query to GEX configuration

        Args:
            sql_query: Oracle SQL query string
            table_name: Target table name
            enable_splitting: Whether to enable compound query splitting

        Returns:
            Dictionary containing conversion results
        """

        logger.info(f"Starting conversion for table: {table_name} (splitting: {enable_splitting})")

        try:
            # Validate inputs
            if not validate_table_exists(table_name):
                raise ValueError(f"Unknown table: {table_name}. Available: {get_all_table_names()}")

            if not sql_query.strip():
                raise ValueError("SQL query cannot be empty")

            # Step 1: Analyze SQL query
            logger.info("Step 1: Analyzing SQL query structure and intent...")
            analysis_result = self.sql_analyzer.analyze_query(sql_query, table_name, enable_splitting)

            logger.info(f"Detected validation type: {analysis_result.get('validation_type')}")
            logger.info(f"Analysis confidence: {analysis_result.get('confidence_score', 0.0):.2f}")

            if enable_splitting and analysis_result.get("is_compound", False):
                logger.info(f"Compound query detected with {len(analysis_result.get('patterns', []))} patterns")
                logger.info(f"Split recommendation: {analysis_result.get('split_recommendation')}")

            # Step 2: Map to GEX expectation type
            logger.info("Step 2: Mapping to GEX expectation type...")
            mapping_result = self.gex_mapper.map_to_gex_expectation(analysis_result)

            if mapping_result.get("is_compound_result", False):
                logger.info(f"Mapped to {mapping_result.get('pattern_count', 0)} compound expectations")
            else:
                logger.info(f"Mapped to expectation: {mapping_result['expectation_type']}")
            logger.info(f"Mapping confidence: {mapping_result.get('mapping_confidence', 0.0):.2f}")

            # Step 3: Extract parameters
            logger.info("Step 3: Extracting parameters...")
            parameters = self.parameter_extractor.extract_parameters(analysis_result, mapping_result)

            if parameters.get("is_compound", False):
                logger.info(f"Extracted parameters for {parameters.get('expectation_count', 0)} expectations")
            else:
                logger.info(f"Extracted {len(parameters)} parameters")

            # Step 4: Generate GEX configuration
            logger.info("Step 4: Generating final GEX configuration...")
            gex_config = self.gex_generator.generate_gex_config(
                analysis_result, mapping_result, parameters
            )

            # Determine overall confidence and result type
            if gex_config.get("conversion_type") == "compound":
                overall_confidence = gex_config.get("overall_confidence", 0.0)
                result_type = "compound"
                expectation_count = gex_config.get("expectation_count", 0)
            else:
                overall_confidence = gex_config.get("meta", {}).get("overall_confidence", 0.0)
                result_type = "single"
                expectation_count = 1

            # Compile results
            conversion_result = {
                "success": True,
                "sql_query": sql_query,
                "table_name": table_name,
                "conversion_type": result_type,
                "expectation_count": expectation_count,
                "splitting_enabled": enable_splitting,
                "analysis": analysis_result,
                "mapping": mapping_result,
                "parameters": parameters,
                "gex_config": gex_config,
                "overall_confidence": overall_confidence
            }

            logger.info(f"Conversion completed successfully! Type: {result_type}, Count: {expectation_count}, Confidence: {overall_confidence:.2f}")

            return conversion_result

        except Exception as e:
            logger.error(f"Conversion failed: {str(e)}")
            return {
                "success": False,
                "sql_query": sql_query,
                "table_name": table_name,
                "conversion_type": "error",
                "expectation_count": 0,
                "splitting_enabled": enable_splitting,
                "error": str(e),
                "overall_confidence": 0.0
            }

    def convert_batch_queries(self, queries: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Convert multiple SQL queries in batch

        Args:
            queries: List of dictionaries with 'sql_query', 'table_name', and optionally 'enable_splitting'

        Returns:
            List of conversion results
        """

        results = []
        successful = 0
        failed = 0

        logger.info(f"Starting batch conversion of {len(queries)} queries...")

        for i, query_info in enumerate(queries):
            logger.info(f"\nProcessing query {i+1}/{len(queries)}")

            sql_query = query_info.get("sql_query", "")
            table_name = query_info.get("table_name", "")
            enable_splitting = query_info.get("enable_splitting", False)

            result = self.convert_single_query(sql_query, table_name, enable_splitting)
            results.append(result)

            if result["success"]:
                successful += 1
            else:
                failed += 1

        logger.info(f"\nBatch conversion completed: {successful} successful, {failed} failed")

        return results

    def create_expectation_suite(self, conversion_results: List[Dict[str, Any]],
                               suite_name: str, table_name: str) -> Dict[str, Any]:
        """Create a complete Great Expectations suite from conversion results"""

        # Extract successful GEX configs
        gex_configs = []
        for result in conversion_results:
            if result.get("success") and "gex_config" in result:
                gex_configs.append(result["gex_config"])

        if not gex_configs:
            raise ValueError("No successful conversions to create suite from")

        suite = self.gex_generator.create_expectation_suite(gex_configs, suite_name, table_name)

        logger.info(f"Created expectation suite '{suite_name}' with {len(gex_configs)} expectations")

        return suite

    def export_results(self, results: Dict[str, Any], output_path: str, format: str = "json"):
        """Export conversion results to file"""

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        if format.lower() == "json":
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
        else:
            raise ValueError(f"Unsupported export format: {format}")

        logger.info(f"Results exported to: {output_file}")

def main():
    """Command-line interface for SQL to GEX converter"""

    parser = argparse.ArgumentParser(description="Convert Oracle SQL to Great Expectations")
    parser.add_argument("--sql", type=str, help="SQL query to convert")
    parser.add_argument("--table", type=str, help="Target table name")
    parser.add_argument("--file", type=str, help="File containing SQL query")
    parser.add_argument("--batch", type=str, help="JSON file with batch queries")
    parser.add_argument("--output", type=str, help="Output file path")
    parser.add_argument("--suite-name", type=str, help="Name for expectation suite")
    parser.add_argument("--list-tables", action="store_true", help="List available tables")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    parser.add_argument("--enable-splitting", action="store_true", help="Enable compound query splitting")
    parser.add_argument("--split-confidence-threshold", type=float, default=0.7,
                       help="Confidence threshold for automatic splitting (default: 0.7)")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Initialize converter
    converter = SQLToGEXConverter()

    # List tables
    if args.list_tables:
        tables = get_all_table_names()
        print(f"Available tables ({len(tables)}):")
        for table in tables:
            print(f"  - {table}")
        return

    # Single query conversion
    if args.sql and args.table:
        result = converter.convert_single_query(args.sql, args.table, args.enable_splitting)

        if args.output:
            converter.export_results(result, args.output)
        else:
            print(json.dumps(result, indent=2))

        return

    # File-based query conversion
    if args.file and args.table:
        with open(args.file, 'r', encoding='utf-8') as f:
            sql_query = f.read().strip()

        result = converter.convert_single_query(sql_query, args.table, args.enable_splitting)

        if args.output:
            converter.export_results(result, args.output)
        else:
            print(json.dumps(result, indent=2))

        return

    # Batch conversion
    if args.batch:
        with open(args.batch, 'r', encoding='utf-8') as f:
            batch_data = json.load(f)

        if isinstance(batch_data, list):
            queries = batch_data
        else:
            queries = batch_data.get("queries", [])

        # Add splitting flag to each query if enabled
        if args.enable_splitting:
            for query in queries:
                query["enable_splitting"] = True

        results = converter.convert_batch_queries(queries)

        # Create expectation suite if requested
        if args.suite_name and args.table:
            suite = converter.create_expectation_suite(results, args.suite_name, args.table)
            output_data = {
                "conversion_results": results,
                "expectation_suite": suite
            }
        else:
            output_data = {"conversion_results": results}

        if args.output:
            converter.export_results(output_data, args.output)
        else:
            print(json.dumps(output_data, indent=2))

        return

    # Show usage if no valid arguments
    print("SQL to GEX Converter")
    print("\nUsage examples:")
    print("  # Convert single query")
    print('  python main.py --sql "SELECT * FROM account WHERE balance < 0" --table account_feature_store')
    print("\n  # Convert with splitting enabled")
    print('  python main.py --sql "SELECT * FROM account WHERE ..." --table account_feature_store --enable-splitting')
    print("\n  # Convert from file")
    print("  python main.py --file query.sql --table account_feature_store --output result.json")
    print("\n  # Batch conversion with splitting")
    print("  python main.py --batch queries.json --output results.json --enable-splitting")
    print("\n  # List available tables")
    print("  python main.py --list-tables")
    print("\nFor API server, run: python -m api.main")

if __name__ == "__main__":
    main()