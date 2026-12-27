# SPDX-License-Identifier: GPL-3.0-or-later
"""QGIS Plugin entry point for OpenDelta-VHR HITL Reviewer."""

from __future__ import annotations


def classFactory(iface):  # noqa: N802 (QGIS API convention)
    """Instantiate the OpenDelta-VHR HITL plugin inside QGIS."""
    from .plugin import OpenDeltaHITLPlugin

    return OpenDeltaHITLPlugin(iface)
