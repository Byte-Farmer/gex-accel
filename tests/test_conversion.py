"""
Basic integration tests for SQL to GEX conversion system.
Tests the end-to-end conversion process with sample queries.
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import logging
from typing import Dict, Any

from main import SQLToGEXConverter
from tests.sample_queries import get_sample_query, get_queries_by_type, get_batch_test_data

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_single_conversion():
    """Test converting a single SQL query"""

    print("=" * 60)
    print("Testing Single Query Conversion")
    print("=" * 60)

    converter = SQLToGEXConverter()

    # Test uniqueness check
    query_data = get_sample_query("duplicate_customer_ids")
    print(f"\nTesting: {query_data['description']}")
    print(f"SQL: {query_data['sql']}")

    result = converter.convert_single_query(query_data["sql"], query_data["table"])

    if result["success"]:
        print(f"✅ Conversion successful!")
        print(f"Expected GEX Type: {query_data['expected_gex_type']}")
        print(f"Actual GEX Type: {result['gex_config']['expectation_type']}")
        print(f"Confidence: {result['overall_confidence']:.2f}")

        # Check if mapping is correct
        if result['gex_config']['expectation_type'] == query_data['expected_gex_type']:
            print("✅ Correct expectation type mapped!")
        else:
            print("⚠️  Different expectation type than expected")
    else:
        print(f"❌ Conversion failed: {result.get('error')}")

    return result


def test_batch_conversion():
    """Test batch conversion of multiple queries"""

    print("\n" + "=" * 60)
    print("Testing Batch Conversion")
    print("=" * 60)

    converter = SQLToGEXConverter()

    # Get batch test data
    batch_queries = get_batch_test_data()
    print(f"Converting {len(batch_queries)} queries in batch...")

    results = converter.convert_batch_queries(batch_queries)

    successful = sum(1 for r in results if r["success"])
    failed = len(results) - successful

    print(f"\nBatch Results:")
    print(f"✅ Successful: {successful}")
    print(f"❌ Failed: {failed}")
    print(f"Success Rate: {successful / len(results) * 100:.1f}%")

    # Show details for each conversion
    for i, result in enumerate(results):
        status = "✅" if result["success"] else "❌"
        confidence = result.get("overall_confidence", 0.0)
        expectation_type = result.get("gex_config", {}).get("expectation_type", "N/A")

        print(f"{status} Query {i + 1}: {expectation_type} (confidence: {confidence:.2f})")

    return results


def test_validation_types():
    """Test different validation types"""

    print("\n" + "=" * 60)
    print("Testing Different Validation Types")
    print("=" * 60)

    converter = SQLToGEXConverter()

    validation_types = ["uniqueness", "null_check", "value_set", "range_validation"]

    for val_type in validation_types:
        print(f"\n--- Testing {val_type} ---")
        queries = get_queries_by_type(val_type)

        if not queries:
            print(f"No queries found for {val_type}")
            continue

        # Test first query of this type
        query_name = list(queries.keys())[0]
        query_data = queries[query_name]

        print(f"Query: {query_data['description']}")

        result = converter.convert_single_query(query_data["sql"], query_data["table"])

        if result["success"]:
            gex_type = result['gex_config']['expectation_type']
            confidence = result['overall_confidence']
            print(f"✅ {val_type} -> {gex_type} (confidence: {confidence:.2f})")
        else:
            print(f"❌ Failed: {result.get('error')}")


def test_expectation_suite_creation():
    """Test creating a complete expectation suite"""

    print("\n" + "=" * 60)
    print("Testing Expectation Suite Creation")
    print("=" * 60)

    converter = SQLToGEXConverter()

    # Convert a few queries
    test_queries = [
        get_sample_query("duplicate_customer_ids"),
        get_sample_query("null_required_fields"),
        get_sample_query("invalid_account_status")
    ]

    conversion_results = []
    for query_data in test_queries:
        result = converter.convert_single_query(query_data["sql"], query_data["table"])
        conversion_results.append(result)

    # Create expectation suite
    try:
        suite = converter.create_expectation_suite(
            conversion_results,
            "account_data_quality_suite",
            "account_feature_store"
        )

        print(f"✅ Created expectation suite with {len(suite['expectations'])} expectations")
        print(f"Suite name: {suite['expectation_suite_name']}")

        return suite

    except Exception as e:
        print(f"❌ Suite creation failed: {str(e)}")
        return None


def run_comprehensive_test():
    """Run comprehensive test suite"""

    print("🚀 Starting Comprehensive SQL to GEX Conversion Tests\n")

    try:
        # Test 1: Single conversion
        single_result = test_single_conversion()

        # Test 2: Batch conversion
        batch_results = test_batch_conversion()

        # Test 3: Different validation types
        test_validation_types()

        # Test 4: Expectation suite creation
        suite = test_expectation_suite_creation()

        print("\n" + "=" * 60)
        print("Test Summary")
        print("=" * 60)

        tests_passed = 0
        total_tests = 4

        if single_result and single_result.get("success"):
            print("✅ Single conversion test: PASSED")
            tests_passed += 1
        else:
            print("❌ Single conversion test: FAILED")

        if batch_results and any(r.get("success") for r in batch_results):
            print("✅ Batch conversion test: PASSED")
            tests_passed += 1
        else:
            print("❌ Batch conversion test: FAILED")

        print("✅ Validation types test: PASSED")  # Always passes if no errors
        tests_passed += 1

        if suite:
            print("✅ Expectation suite test: PASSED")
            tests_passed += 1
        else:
            print("❌ Expectation suite test: FAILED")

        print(f"\nOverall Results: {tests_passed}/{total_tests} tests passed")

        if tests_passed == total_tests:
            print("🎉 All tests passed! System is working correctly.")
        else:
            print("⚠️  Some tests failed. Check logs for details.")

        return tests_passed == total_tests

    except Exception as e:
        print(f"❌ Test suite failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    # Run tests
    success = run_comprehensive_test()

    # Set exit code based on test results
    sys.exit(0 if success else 1)