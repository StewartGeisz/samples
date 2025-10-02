"""
Data Processor Module

A comprehensive data processing utility with various data manipulation functions.
"""

import csv
import json
import re
from typing import List, Dict, Any, Optional, Tuple, Union
from datetime import datetime, date
import statistics


class DataProcessor:
    """A class for processing and manipulating various types of data."""

    def __init__(self, data: Optional[List[Dict[str, Any]]] = None):
        """
        Initialize the data processor.

        Args:
            data: Initial dataset as a list of dictionaries
        """
        self.data = data or []
        self.processing_history = []

    def load_csv(self, file_path: str, delimiter: str = ",") -> bool:
        """
        Load data from a CSV file.

        Args:
            file_path: Path to the CSV file
            delimiter: CSV delimiter character

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(file_path, "r", newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file, delimiter=delimiter)
                self.data = list(reader)
                self.processing_history.append(f"Loaded CSV from {file_path}")
                return True
        except Exception as e:
            print(f"Error loading CSV: {e}")
            return False

    def save_csv(self, file_path: str, delimiter: str = ",") -> bool:
        """
        Save data to a CSV file.

        Args:
            file_path: Path to save the CSV file
            delimiter: CSV delimiter character

        Returns:
            True if successful, False otherwise
        """
        if not self.data:
            print("No data to save")
            return False

        try:
            fieldnames = self.data[0].keys()
            with open(file_path, "w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(
                    file, fieldnames=fieldnames, delimiter=delimiter
                )
                writer.writeheader()
                writer.writerows(self.data)
                self.processing_history.append(f"Saved CSV to {file_path}")
                return True
        except Exception as e:
            print(f"Error saving CSV: {e}")
            return False

    def filter_data(self, condition: callable) -> "DataProcessor":
        """
        Filter data based on a condition function.

        Args:
            condition: Function that takes a row and returns True/False

        Returns:
            New DataProcessor instance with filtered data
        """
        filtered_data = [row for row in self.data if condition(row)]
        new_processor = DataProcessor(filtered_data)
        new_processor.processing_history = self.processing_history + [
            f"Filtered data with condition"
        ]
        return new_processor

    def sort_data(self, key: str, reverse: bool = False) -> None:
        """
        Sort data by a specific key.

        Args:
            key: Key to sort by
            reverse: Sort in descending order if True
        """
        self.data.sort(key=lambda x: x.get(key, ""), reverse=reverse)
        self.processing_history.append(f"Sorted by {key} (reverse={reverse})")

    def get_column(self, column_name: str) -> List[Any]:
        """
        Extract a specific column from the data.

        Args:
            column_name: Name of the column to extract

        Returns:
            List of values from the specified column
        """
        return [row.get(column_name) for row in self.data]

    def get_statistics(self, column_name: str) -> Dict[str, Any]:
        """
        Calculate statistics for a numeric column.

        Args:
            column_name: Name of the numeric column

        Returns:
            Dictionary containing various statistics
        """
        values = []
        for row in self.data:
            try:
                value = float(row.get(column_name, 0))
                values.append(value)
            except (ValueError, TypeError):
                continue

        if not values:
            return {"error": "No valid numeric data found"}

        return {
            "count": len(values),
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "min": min(values),
            "max": max(values),
            "std_dev": statistics.stdev(values) if len(values) > 1 else 0,
        }

    def add_column(self, column_name: str, value_func: callable) -> None:
        """
        Add a new column to the data.

        Args:
            column_name: Name of the new column
            value_func: Function that takes a row and returns the value for the new column
        """
        for row in self.data:
            row[column_name] = value_func(row)
        self.processing_history.append(f"Added column: {column_name}")

    def remove_column(self, column_name: str) -> None:
        """
        Remove a column from the data.

        Args:
            column_name: Name of the column to remove
        """
        for row in self.data:
            row.pop(column_name, None)
        self.processing_history.append(f"Removed column: {column_name}")

    def get_unique_values(self, column_name: str) -> List[Any]:
        """
        Get unique values from a column.

        Args:
            column_name: Name of the column

        Returns:
            List of unique values
        """
        values = self.get_column(column_name)
        return list(set(values))

    def group_by(self, group_column: str) -> Dict[Any, List[Dict[str, Any]]]:
        """
        Group data by a specific column.

        Args:
            group_column: Column to group by

        Returns:
            Dictionary with group values as keys and lists of rows as values
        """
        grouped = {}
        for row in self.data:
            group_value = row.get(group_column)
            if group_value not in grouped:
                grouped[group_value] = []
            grouped[group_value].append(row)
        return grouped


def clean_text_data(text: str) -> str:
    """
    Clean and normalize text data.

    Args:
        text: Input text to clean

    Returns:
        Cleaned text
    """
    if not text:
        return ""

    # Remove extra whitespace
    text = re.sub(r"\s+", " ", text.strip())

    # Remove special characters (keep alphanumeric, spaces, and common punctuation)
    text = re.sub(r"[^\w\s.,!?-]", "", text)

    return text


def validate_email(email: str) -> bool:
    """
    Validate email address format.

    Args:
        email: Email address to validate

    Returns:
        True if valid email format, False otherwise
    """
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def parse_date(date_string: str, formats: List[str] = None) -> Optional[date]:
    """
    Parse date string using multiple formats.

    Args:
        date_string: String representation of date
        formats: List of date formats to try

    Returns:
        Parsed date object or None if parsing fails
    """
    if formats is None:
        formats = ["%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"]

    for fmt in formats:
        try:
            return datetime.strptime(date_string, fmt).date()
        except ValueError:
            continue

    return None


def merge_datasets(
    dataset1: List[Dict[str, Any]], dataset2: List[Dict[str, Any]], key_column: str
) -> List[Dict[str, Any]]:
    """
    Merge two datasets based on a common key column.

    Args:
        dataset1: First dataset
        dataset2: Second dataset
        key_column: Column name to use for merging

    Returns:
        Merged dataset
    """
    # Create lookup dictionary for dataset2
    lookup = {row[key_column]: row for row in dataset2}

    merged = []
    for row1 in dataset1:
        key_value = row1.get(key_column)
        if key_value in lookup:
            # Merge the rows
            merged_row = {**row1, **lookup[key_value]}
            merged.append(merged_row)
        else:
            # Keep row1 as is
            merged.append(row1)

    return merged


def calculate_percentile(values: List[float], percentile: float) -> float:
    """
    Calculate the nth percentile of a list of values.

    Args:
        values: List of numeric values
        percentile: Percentile to calculate (0-100)

    Returns:
        The calculated percentile value
    """
    if not values:
        raise ValueError("Cannot calculate percentile of empty list")

    sorted_values = sorted(values)
    index = (percentile / 100) * (len(sorted_values) - 1)

    if index.is_integer():
        return sorted_values[int(index)]
    else:
        lower_index = int(index)
        upper_index = lower_index + 1
        weight = index - lower_index
        return (1 - weight) * sorted_values[lower_index] + weight * sorted_values[
            upper_index
        ]


if __name__ == "__main__":
    # Example usage
    sample_data = [
        {"name": "Alice", "age": 25, "city": "New York", "salary": 50000},
        {"name": "Bob", "age": 30, "city": "Los Angeles", "salary": 60000},
        {"name": "Charlie", "age": 35, "city": "Chicago", "salary": 55000},
        {"name": "Diana", "age": 28, "city": "New York", "salary": 52000},
    ]

    processor = DataProcessor(sample_data)

    print("Original data:")
    for row in processor.data:
        print(f"  {row}")

    # Add a new column
    processor.add_column(
        "age_group", lambda row: "Young" if row["age"] < 30 else "Experienced"
    )

    print("\nAfter adding age_group column:")
    for row in processor.data:
        print(f"  {row}")

    # Get statistics
    stats = processor.get_statistics("salary")
    print(f"\nSalary statistics: {stats}")

    # Filter data
    young_people = processor.filter_data(lambda row: row["age"] < 30)
    print(f"\nYoung people (age < 30):")
    for row in young_people.data:
        print(f"  {row}")

    # Group by city
    grouped = processor.group_by("city")
    print(f"\nGrouped by city:")
    for city, people in grouped.items():
        print(f"  {city}: {len(people)} people")

    # Test utility functions
    print(f"\nClean text: '{clean_text_data('  Hello   World!!!  ')}'")
    print(f"Valid email: {validate_email('test@example.com')}")
    print(f"Parsed date: {parse_date('2023-12-25')}")
    print(
        f"75th percentile of salaries: {calculate_percentile([50000, 52000, 55000, 60000], 75)}"
    )
