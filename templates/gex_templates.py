"""
Great Expectations JSON templates for all supported expectation types.
Templates use placeholder values that get replaced with actual parameters.
"""

from typing import Dict, Any, List
import json

# Base template structure that all expectations inherit
BASE_TEMPLATE = {
    "expectation_type": "",
    "kwargs": {},
    "meta": {
        "notes": {
            "format": "markdown",
            "content": ""
        },
        "conversion_notes": "",
        "original_sql": "",
        "confidence_score": 0.0
    }
}

# Template registry for all supported expectation types
GEX_TEMPLATES: Dict[str, Dict[str, Any]] = {

    # Metadata Expectations
    "expect_column_to_exist": {
        "expectation_type": "expect_column_to_exist",
        "kwargs": {
            "column": "{column_name}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that column '{column_name}' exists in the table"
            }
        }
    },

    "expect_table_column_count_to_equal": {
        "expectation_type": "expect_table_column_count_to_equal",
        "kwargs": {
            "value": "{column_count}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that table has exactly {column_count} columns"
            }
        }
    },

    # Row-Level Expectations
    "expect_column_values_to_not_be_null": {
        "expectation_type": "expect_column_values_to_not_be_null",
        "kwargs": {
            "column": "{column_name}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that all values in column '{column_name}' are not null"
            }
        }
    },

    "expect_column_values_to_be_in_set": {
        "expectation_type": "expect_column_values_to_be_in_set",
        "kwargs": {
            "column": "{column_name}",
            "value_set": "{value_set}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that all values in column '{column_name}' are in allowed set"
            }
        }
    },

    # Pattern Matching Expectations
    "expect_column_values_to_match_like_pattern": {
        "expectation_type": "expect_column_values_to_match_like_pattern",
        "kwargs": {
            "column": "{column_name}",
            "like_pattern": "{pattern}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that values in column '{column_name}' match pattern '{pattern}'"
            }
        }
    },

    "expect_column_values_to_not_match_like_pattern": {
        "expectation_type": "expect_column_values_to_not_match_like_pattern",
        "kwargs": {
            "column": "{column_name}",
            "like_pattern": "{pattern}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that values in column '{column_name}' do not match pattern '{pattern}'"
            }
        }
    },

    # Aggregate Expectations
    "expect_column_min_to_be_between": {
        "expectation_type": "expect_column_min_to_be_between",
        "kwargs": {
            "column": "{column_name}",
            "min_value": "{min_value}",
            "max_value": "{max_value}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that minimum value of column '{column_name}' is between {min_value} and {max_value}"
            }
        }
    },

    "expect_column_max_to_be_between": {
        "expectation_type": "expect_column_max_to_be_between",
        "kwargs": {
            "column": "{column_name}",
            "min_value": "{min_value}",
            "max_value": "{max_value}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that maximum value of column '{column_name}' is between {min_value} and {max_value}"
            }
        }
    },

    # Pairwise Expectations
    "expect_column_pair_values_to_be_equal": {
        "expectation_type": "expect_column_pair_values_to_be_equal",
        "kwargs": {
            "column_A": "{column_a}",
            "column_B": "{column_b}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that values in column '{column_a}' equal values in column '{column_b}'"
            }
        }
    },

    "expect_column_pair_values_a_to_be_greater_than_b": {
        "expectation_type": "expect_column_pair_values_a_to_be_greater_than_b",
        "kwargs": {
            "column_A": "{column_a}",
            "column_B": "{column_b}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that values in column '{column_a}' are greater than values in column '{column_b}'"
            }
        }
    },

    # Uniqueness Expectations
    "expect_column_values_to_be_unique": {
        "expectation_type": "expect_column_values_to_be_unique",
        "kwargs": {
            "column": "{column_name}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that all values in column '{column_name}' are unique"
            }
        }
    },

    "expect_unique_value_count_to_be_between": {
        "expectation_type": "expect_unique_value_count_to_be_between",
        "kwargs": {
            "column": "{column_name}",
            "min_value": "{min_value}",
            "max_value": "{max_value}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that number of unique values in column '{column_name}' is between {min_value} and {max_value}"
            }
        }
    },

    # Statistical Expectations
    "expect_column_mean_to_be_between": {
        "expectation_type": "expect_column_mean_to_be_between",
        "kwargs": {
            "column": "{column_name}",
            "min_value": "{min_value}",
            "max_value": "{max_value}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that mean of column '{column_name}' is between {min_value} and {max_value}"
            }
        }
    },

    "expect_column_median_to_be_between": {
        "expectation_type": "expect_column_median_to_be_between",
        "kwargs": {
            "column": "{column_name}",
            "min_value": "{min_value}",
            "max_value": "{max_value}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that median of column '{column_name}' is between {min_value} and {max_value}"
            }
        }
    },

    # Custom Expectations
    "expect_column_values_to_be_between": {
        "expectation_type": "expect_column_values_to_be_between",
        "kwargs": {
            "column": "{column_name}",
            "min_value": "{min_value}",
            "max_value": "{max_value}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that all values in column '{column_name}' are between {min_value} and {max_value}"
            }
        }
    },

    "expect_table_row_count_to_equal": {
        "expectation_type": "expect_table_row_count_to_equal",
        "kwargs": {
            "value": "{row_count}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that table has exactly {row_count} rows"
            }
        }
    },

    "expect_table_row_count_to_be_between": {
        "expectation_type": "expect_table_row_count_to_be_between",
        "kwargs": {
            "min_value": "{min_value}",
            "max_value": "{max_value}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Validates that table row count is between {min_value} and {max_value}"
            }
        }
    },

    # Custom complex expectations
    "expect_compound": {
        "expectation_type": "expect_compound",
        "kwargs": {
            "expectation_config": "{compound_config}"
        },
        "meta": {
            "notes": {
                "format": "markdown",
                "content": "Complex validation requiring multiple expectations"
            }
        }
    }
}


def get_template(expectation_type: str) -> Dict[str, Any]:
    """Get GEX template by expectation type"""
    template = GEX_TEMPLATES.get(expectation_type)
    if not template:
        raise ValueError(f"Unsupported expectation type: {expectation_type}")
    return json.loads(json.dumps(template))  # Deep copy


def get_available_expectations() -> List[str]:
    """Get list of all supported expectation types"""
    return list(GEX_TEMPLATES.keys())


def populate_template(expectation_type: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Populate template with actual parameter values"""
    template = get_template(expectation_type)

    # Convert template to JSON string for substitution
    template_str = json.dumps(template)

    # Replace placeholders with actual values
    for key, value in parameters.items():
        placeholder = "{" + key + "}"
        if isinstance(value, (list, dict)):
            value_str = json.dumps(value)
        else:
            value_str = str(value)
        template_str = template_str.replace(placeholder, value_str)

    # Convert back to dict
    populated_template = json.loads(template_str)

    # Add metadata
    if "original_sql" in parameters:
        populated_template["meta"]["original_sql"] = parameters["original_sql"]
    if "confidence_score" in parameters:
        populated_template["meta"]["confidence_score"] = parameters["confidence_score"]
    if "conversion_notes" in parameters:
        populated_template["meta"]["conversion_notes"] = parameters["conversion_notes"]

    return populated_template


def validate_template_parameters(expectation_type: str, parameters: Dict[str, Any]) -> List[str]:
    """Validate that required parameters are provided for template"""
    template = get_template(expectation_type)
    template_str = json.dumps(template)

    # Find all placeholders in template
    import re
    placeholders = re.findall(r'\{(\w+)\}', template_str)

    missing_params = []
    for placeholder in placeholders:
        if placeholder not in parameters:
            missing_params.append(placeholder)

    return missing_params