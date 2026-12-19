"""Common infrastructure package used by every Parking + EV service.

Typical usage::

    from py_common.config import BaseServiceSettings
    from py_common.app_factory import create_app

    app = create_app("example-service", BaseServiceSettings())
"""

from .config import BaseServiceSettings
from .errors import AppError

__all__ = ["AppError", "BaseServiceSettings"]
