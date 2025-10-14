"""
Template Engine - Jinja2-based code generation.

Renders Python adapters, models, and tests from templates.
"""

import logging
from pathlib import Path
from typing import Any, Dict

from jinja2 import Environment, FileSystemLoader, select_autoescape

logger = logging.getLogger(__name__)


class TemplateEngine:
    """
    Jinja2 template engine for code generation.
    
    Features:
    - Type-safe templates
    - Custom filters for Python codegen
    - Auto-formatting (black-compatible)
    """
    
    def __init__(self, template_dir: Path | None = None):
        """
        Initialize template engine.
        
        Args:
            template_dir: Path to templates directory.
                         Defaults to app/core/generation/templates/
        """
        if template_dir is None:
            template_dir = Path(__file__).parent / "templates"
        
        self.template_dir = Path(template_dir)
        
        # Create Jinja2 environment
        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        
        # Register custom filters
        self._register_filters()
        
        logger.debug(f"TemplateEngine initialized with {self.template_dir}")
    
    def render(self, template_name: str, context: Dict[str, Any]) -> str:
        """
        Render a template with given context.
        
        Args:
            template_name: Template file name (e.g. 'adapter_base.py.j2')
            context: Template variables
        
        Returns:
            Rendered template as string
        
        Raises:
            jinja2.TemplateNotFound: Template doesn't exist
        """
        template = self.env.get_template(template_name)
        rendered = template.render(**context)
        
        logger.debug(f"Rendered template: {template_name}")
        return rendered
    
    def _register_filters(self):
        """Register custom Jinja2 filters for Python codegen."""
        import re
        
        def to_snake_case(name: str) -> str:
            """Convert CamelCase to snake_case."""
            name = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
            name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
            return name.lower()
        
        def to_pascal_case(name: str) -> str:
            """Convert snake_case to PascalCase."""
            parts = name.replace("-", "_").split("_")
            return "".join(word.capitalize() for word in parts)
        
        def to_method_name(path: str) -> str:
            """Convert API path to Python method name."""
            # /v1/customers/{id} -> get_customer
            # Remove path parameters
            path = re.sub(r"\{[^}]+\}", "", path)
            # Remove version prefix
            path = re.sub(r"^/v\d+/", "", path)
            # Clean and convert
            path = path.strip("/").replace("/", "_").replace("-", "_")
            return path.lower()
        
        def openapi_type_to_python(openapi_type: str, format_: str | None = None) -> str:
            """Convert OpenAPI type to Python type hint."""
            type_map = {
                "string": "str",
                "integer": "int",
                "number": "float",
                "boolean": "bool",
                "array": "List",
                "object": "Dict[str, Any]",
            }
            
            # Handle formats
            if format_ == "date-time":
                return "datetime"
            elif format_ == "uuid":
                return "UUID"
            
            return type_map.get(openapi_type, "Any")
        
        # Register filters
        self.env.filters["to_snake_case"] = to_snake_case
        self.env.filters["to_pascal_case"] = to_pascal_case
        self.env.filters["to_method_name"] = to_method_name
        self.env.filters["openapi_type_to_python"] = openapi_type_to_python
        
        logger.debug("Custom Jinja2 filters registered")