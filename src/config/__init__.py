"""Configuration package.

Public surface:
    Settings, get_settings  -- validated, cached application settings.
    Environment             -- deployment environment enum.

Usage:
    from src.config import get_settings
    settings = get_settings()
"""

from src.config.environments import Environment
from src.config.settings import Settings, get_settings

__all__ = ["Environment", "Settings", "get_settings"]