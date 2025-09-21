# backend/api/__init__.py
"""API routes and endpoints"""

from . import auth, trains, tracks, signals, analytics

__all__ = ['auth', 'trains', 'tracks', 'signals', 'analytics']
