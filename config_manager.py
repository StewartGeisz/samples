"""
Configuration Manager Module

A flexible configuration management system supporting multiple formats and sources.
"""

import os
import json
import yaml
import configparser
from typing import Any, Dict, Optional, Union, List
from pathlib import Path
import logging


class ConfigManager:
    """A comprehensive configuration management class."""

    def __init__(
        self,
        config_file: Optional[str] = None,
        default_config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the configuration manager.

        Args:
            config_file: Path to configuration file
            default_config: Default configuration dictionary
        """
        self.config_file = config_file
        self.config = default_config or {}
        self.logger = logging.getLogger(__name__)

        if config_file and os.path.exists(config_file):
            self.load_config(config_file)

    def load_config(self, file_path: str) -> bool:
        """
        Load configuration from a file.

        Args:
            file_path: Path to the configuration file

        Returns:
            True if successful, False otherwise
        """
        try:
            file_ext = Path(file_path).suffix.lower()

            if file_ext == ".json":
                with open(file_path, "r", encoding="utf-8") as f:
                    self.config.update(json.load(f))
            elif file_ext in [".yml", ".yaml"]:
                with open(file_path, "r", encoding="utf-8") as f:
                    self.config.update(yaml.safe_load(f))
            elif file_ext == ".ini":
                self._load_ini_config(file_path)
            else:
                self.logger.error(f"Unsupported file format: {file_ext}")
                return False

            self.logger.info(f"Configuration loaded from {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Error loading configuration: {e}")
            return False

    def _load_ini_config(self, file_path: str) -> None:
        """
        Load INI configuration file.

        Args:
            file_path: Path to the INI file
        """
        config_parser = configparser.ConfigParser()
        config_parser.read(file_path)

        for section in config_parser.sections():
            self.config[section] = {}
            for key, value in config_parser.items(section):
                # Try to convert to appropriate type
                try:
                    if value.lower() in ["true", "false"]:
                        self.config[section][key] = value.lower() == "true"
                    elif value.isdigit():
                        self.config[section][key] = int(value)
                    elif value.replace(".", "").isdigit():
                        self.config[section][key] = float(value)
                    else:
                        self.config[section][key] = value
                except ValueError:
                    self.config[section][key] = value

    def save_config(
        self, file_path: Optional[str] = None, format: str = "json"
    ) -> bool:
        """
        Save configuration to a file.

        Args:
            file_path: Path to save the configuration file
            format: Output format ('json', 'yaml', 'ini')

        Returns:
            True if successful, False otherwise
        """
        if file_path is None:
            file_path = self.config_file or "config.json"

        try:
            if format == "json":
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(self.config, f, indent=2, ensure_ascii=False)
            elif format == "yaml":
                with open(file_path, "w", encoding="utf-8") as f:
                    yaml.dump(
                        self.config, f, default_flow_style=False, allow_unicode=True
                    )
            elif format == "ini":
                self._save_ini_config(file_path)
            else:
                self.logger.error(f"Unsupported format: {format}")
                return False

            self.logger.info(f"Configuration saved to {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"Error saving configuration: {e}")
            return False

    def _save_ini_config(self, file_path: str) -> None:
        """
        Save configuration as INI file.

        Args:
            file_path: Path to save the INI file
        """
        config_parser = configparser.ConfigParser()

        for section, items in self.config.items():
            if isinstance(items, dict):
                config_parser.add_section(section)
                for key, value in items.items():
                    config_parser.set(section, key, str(value))

        with open(file_path, "w", encoding="utf-8") as f:
            config_parser.write(f)

    def get(self, key: str, default: Any = None, separator: str = ".") -> Any:
        """
        Get a configuration value using dot notation.

        Args:
            key: Configuration key (supports dot notation for nested keys)
            default: Default value if key not found
            separator: Separator for nested keys

        Returns:
            Configuration value or default
        """
        keys = key.split(separator)
        value = self.config

        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default

    def set(self, key: str, value: Any, separator: str = ".") -> None:
        """
        Set a configuration value using dot notation.

        Args:
            key: Configuration key (supports dot notation for nested keys)
            value: Value to set
            separator: Separator for nested keys
        """
        keys = key.split(separator)
        config = self.config

        # Navigate to the parent of the target key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        # Set the value
        config[keys[-1]] = value

    def has_key(self, key: str, separator: str = ".") -> bool:
        """
        Check if a configuration key exists.

        Args:
            key: Configuration key to check
            separator: Separator for nested keys

        Returns:
            True if key exists, False otherwise
        """
        return self.get(key, separator=separator) is not None

    def delete(self, key: str, separator: str = ".") -> bool:
        """
        Delete a configuration key.

        Args:
            key: Configuration key to delete
            separator: Separator for nested keys

        Returns:
            True if key was deleted, False if not found
        """
        keys = key.split(separator)
        config = self.config

        try:
            # Navigate to the parent of the target key
            for k in keys[:-1]:
                config = config[k]

            # Delete the key
            del config[keys[-1]]
            return True
        except (KeyError, TypeError):
            return False

    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get all configuration values in a section.

        Args:
            section: Section name

        Returns:
            Dictionary of section values
        """
        return self.config.get(section, {})

    def set_section(self, section: str, values: Dict[str, Any]) -> None:
        """
        Set all configuration values in a section.

        Args:
            section: Section name
            values: Dictionary of values to set
        """
        self.config[section] = values

    def merge_config(
        self, other_config: Dict[str, Any], overwrite: bool = True
    ) -> None:
        """
        Merge another configuration dictionary.

        Args:
            other_config: Configuration to merge
            overwrite: Whether to overwrite existing keys
        """
        if overwrite:
            self.config.update(other_config)
        else:
            for key, value in other_config.items():
                if key not in self.config:
                    self.config[key] = value

    def get_all_keys(self, separator: str = ".") -> List[str]:
        """
        Get all configuration keys as a flat list.

        Args:
            separator: Separator for nested keys

        Returns:
            List of all configuration keys
        """
        keys = []

        def _collect_keys(data, prefix=""):
            if isinstance(data, dict):
                for key, value in data.items():
                    new_prefix = f"{prefix}{separator}{key}" if prefix else key
                    keys.append(new_prefix)
                    _collect_keys(value, new_prefix)

        _collect_keys(self.config)
        return keys

    def validate_config(self, schema: Dict[str, Any]) -> Dict[str, List[str]]:
        """
        Validate configuration against a schema.

        Args:
            schema: Schema defining required keys and their types

        Returns:
            Dictionary of validation errors
        """
        errors = {}

        for key, expected_type in schema.items():
            value = self.get(key)

            if value is None:
                errors[key] = [f"Required key '{key}' is missing"]
            elif not isinstance(value, expected_type):
                errors[key] = [
                    f"Key '{key}' should be of type {expected_type.__name__}, got {type(value).__name__}"
                ]

        return errors


def load_env_config(prefix: str = "APP_") -> Dict[str, Any]:
    """
    Load configuration from environment variables.

    Args:
        prefix: Prefix for environment variables to include

    Returns:
        Dictionary of configuration values
    """
    config = {}

    for key, value in os.environ.items():
        if key.startswith(prefix):
            # Remove prefix and convert to lowercase
            config_key = key[len(prefix) :].lower()

            # Try to convert to appropriate type
            try:
                if value.lower() in ["true", "false"]:
                    config[config_key] = value.lower() == "true"
                elif value.isdigit():
                    config[config_key] = int(value)
                elif value.replace(".", "").isdigit():
                    config[config_key] = float(value)
                else:
                    config[config_key] = value
            except ValueError:
                config[config_key] = value

    return config


def create_config_template(
    schema: Dict[str, Any], output_file: str, format: str = "json"
) -> bool:
    """
    Create a configuration template file from a schema.

    Args:
        schema: Schema defining the configuration structure
        output_file: Path to save the template file
        format: Output format ('json', 'yaml', 'ini')

    Returns:
        True if successful, False otherwise
    """
    try:
        template = {}

        for key, expected_type in schema.items():
            if expected_type == str:
                template[key] = "your_value_here"
            elif expected_type == int:
                template[key] = 0
            elif expected_type == float:
                template[key] = 0.0
            elif expected_type == bool:
                template[key] = False
            elif expected_type == list:
                template[key] = []
            elif expected_type == dict:
                template[key] = {}

        config_manager = ConfigManager()
        config_manager.config = template
        return config_manager.save_config(output_file, format)

    except Exception as e:
        logging.error(f"Error creating config template: {e}")
        return False


def validate_config_file(
    file_path: str, schema: Dict[str, Any]
) -> Dict[str, List[str]]:
    """
    Validate a configuration file against a schema.

    Args:
        file_path: Path to the configuration file
        schema: Schema defining required keys and their types

    Returns:
        Dictionary of validation errors
    """
    config_manager = ConfigManager()
    if config_manager.load_config(file_path):
        return config_manager.validate_config(schema)
    else:
        return {"file": ["Could not load configuration file"]}


if __name__ == "__main__":
    # Example usage
    config_manager = ConfigManager()

    # Set some configuration values
    config_manager.set("database.host", "localhost")
    config_manager.set("database.port", 5432)
    config_manager.set("database.name", "myapp")
    config_manager.set("app.debug", True)
    config_manager.set("app.log_level", "INFO")

    # Create a section
    config_manager.set_section(
        "email",
        {
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "use_tls": True,
            "username": "user@example.com",
        },
    )

    print("Configuration:")
    print(f"  Database host: {config_manager.get('database.host')}")
    print(f"  Database port: {config_manager.get('database.port')}")
    print(f"  App debug: {config_manager.get('app.debug')}")
    print(f"  Email settings: {config_manager.get_section('email')}")

    # Save configuration
    config_manager.save_config("example_config.json", "json")
    config_manager.save_config("example_config.yaml", "yaml")
    config_manager.save_config("example_config.ini", "ini")

    # Load environment variables
    env_config = load_env_config("APP_")
    if env_config:
        print(f"Environment config: {env_config}")

    # Validate configuration
    schema = {"database.host": str, "database.port": int, "app.debug": bool}

    errors = config_manager.validate_config(schema)
    if errors:
        print(f"Validation errors: {errors}")
    else:
        print("Configuration is valid!")

    # Get all keys
    all_keys = config_manager.get_all_keys()
    print(f"All configuration keys: {all_keys}")
