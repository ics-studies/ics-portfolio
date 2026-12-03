"""Compatibility re-exports for the CRE-OS MIT-Arbiter evaluator."""

import sys

import ics_cre_os.mit_arbiter as _shared

sys.modules[__name__] = _shared
