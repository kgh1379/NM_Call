# models/__init__.py
from .patient import Patient
from .template import Template, TemplateManager

__all__ = ['Patient', 'Template', 'TemplateManager']