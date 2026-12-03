"""Compatibility re-exports for the CRE-OS MIT-Arbiter models."""

import sys

import ics_cre_os.mit_arbiter_models as _shared

sys.modules[__name__] = _shared
