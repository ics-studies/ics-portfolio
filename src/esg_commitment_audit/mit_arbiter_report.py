"""Compatibility re-exports for the CRE-OS MIT-Arbiter renderers."""

import sys

import ics_cre_os.mit_arbiter_report as _shared

sys.modules[__name__] = _shared
