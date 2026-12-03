"""Compatibility re-exports for the CRE-OS MIT-Arbiter Pressure suite."""

import sys

import ics_cre_os.mit_arbiter_pressure as _shared

sys.modules[__name__] = _shared
