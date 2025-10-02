"""
Calculator Module

A simple calculator implementation with basic arithmetic operations.
"""

import math
from typing import Union, List, Optional


class Calculator:
    """A basic calculator class that performs arithmetic operations."""

    def __init__(self, name: str = "Default Calculator"):
        """
        Initialize the calculator.

        Args:
            name (str): Name of the calculator instance
        """
        self.name = name
        self.history: List[str] = []

    def add(self, a: Union[int, float], b: Union[int, float]) -> Union[int, float]:
        """
        Add two numbers.

        Args:
            a: First number
            b: Second number

        Returns:
            Sum of the two numbers
        """
        result = a + b
        self.history.append(f"{a} + {b} = {result}")
        return result

    def subtract(self, a: Union[int, float], b: Union[int, float]) -> Union[int, float]:
        """
        Subtract second number from first number.

        Args:
            a: First number
            b: Second number

        Returns:
            Difference of the two numbers
        """
        result = a - b
        self.history.append(f"{a} - {b} = {result}")
        return result

    def multiply(self, a: Union[int, float], b: Union[int, float]) -> Union[int, float]:
        """
        Multiply two numbers.

        Args:
            a: First number
            b: Second number

        Returns:
            Product of the two numbers
        """
        result = a * b
        self.history.append(f"{a} * {b} = {result}")
        return result

    def divide(self, a: Union[int, float], b: Union[int, float]) -> Optional[float]:
        """
        Divide first number by second number.

        Args:
            a: First number (dividend)
            b: Second number (divisor)

        Returns:
            Quotient of the division, or None if division by zero
        """
        if b == 0:
            self.history.append(f"{a} / {b} = Error (Division by zero)")
            return None
        result = a / b
        self.history.append(f"{a} / {b} = {result}")
        return result

    def power(
        self, base: Union[int, float], exponent: Union[int, float]
    ) -> Union[int, float]:
        """
        Raise base to the power of exponent.

        Args:
            base: The base number
            exponent: The exponent

        Returns:
            Result of the exponentiation
        """
        result = math.pow(base, exponent)
        self.history.append(f"{base} ^ {exponent} = {result}")
        return result

    def get_history(self) -> List[str]:
        """
        Get the calculation history.

        Returns:
            List of calculation strings
        """
        return self.history.copy()

    def clear_history(self) -> None:
        """Clear the calculation history."""
        self.history.clear()


def calculate_average(numbers: List[Union[int, float]]) -> Optional[float]:
    """
    Calculate the average of a list of numbers.

    Args:
        numbers: List of numbers to average

    Returns:
        Average of the numbers, or None if list is empty
    """
    if not numbers:
        return None
    return sum(numbers) / len(numbers)


def calculate_factorial(n: int) -> int:
    """
    Calculate the factorial of a non-negative integer.

    Args:
        n: Non-negative integer

    Returns:
        Factorial of n

    Raises:
        ValueError: If n is negative
    """
    if n < 0:
        raise ValueError("Factorial is not defined for negative numbers")
    if n == 0 or n == 1:
        return 1
    return n * calculate_factorial(n - 1)


def is_prime(n: int) -> bool:
    """
    Check if a number is prime.

    Args:
        n: Integer to check

    Returns:
        True if the number is prime, False otherwise
    """
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False

    for i in range(3, int(math.sqrt(n)) + 1, 2):
        if n % i == 0:
            return False
    return True


if __name__ == "__main__":
    # Example usage
    calc = Calculator("My Calculator")

    print(f"Using {calc.name}")
    print(f"5 + 3 = {calc.add(5, 3)}")
    print(f"10 - 4 = {calc.subtract(10, 4)}")
    print(f"6 * 7 = {calc.multiply(6, 7)}")
    print(f"15 / 3 = {calc.divide(15, 3)}")
    print(f"2 ^ 8 = {calc.power(2, 8)}")

    print("\nCalculation History:")
    for entry in calc.get_history():
        print(f"  {entry}")

    print(f"\nAverage of [1, 2, 3, 4, 5]: {calculate_average([1, 2, 3, 4, 5])}")
    print(f"Factorial of 5: {calculate_factorial(5)}")
    print(f"Is 17 prime? {is_prime(17)}")
