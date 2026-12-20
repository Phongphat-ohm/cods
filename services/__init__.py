"""
Services Package for CODS (Lazy Imports)
Prevents eager loading of openpyxl, lxml, and SQLite before the Splash Screen appears.
"""
import importlib

__all__ = [
    "excel_service",
    "docx_service",
    "storage_service",
    "icon_service",
    "startup_service",
    "template_share_service",
]


def __getattr__(name: str):
    if name in __all__:
        module = importlib.import_module(f".{name}", __name__)
        globals()[name] = module
        return module
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
