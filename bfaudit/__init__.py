"""Benchmark Fidelity Audit: do items that a validator accepts behave more like a reference benchmark than items it rejects?"""
__version__ = "0.1.0"
from .data import AuditData, DataProblem, load          # noqa: F401
from .audit import Settings, run_audit                  # noqa: F401
