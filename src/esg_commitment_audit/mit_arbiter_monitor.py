"""Compatibility re-exports for the CRE-OS MIT-Arbiter Monitor."""

import sys

import ics_cre_os.mit_arbiter_monitor as _shared

sys.modules[__name__] = _shared
