"""Adapter implementations. Importing this module registers them all.

Adding a provider (FR-12): create the module, then add one import line here.
Nothing else in the codebase changes.
"""

from . import anam, mock, tavus  # noqa: F401
