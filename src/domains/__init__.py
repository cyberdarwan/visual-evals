"""Auto-register all built-in visual task domains."""

from src.domains.base import DomainGenerator, get_domain, list_domains, register_domain
from src.domains.charts import FinancialChartsGenerator
from src.domains.flowcharts import FlowchartsGenerator
from src.domains.floorplans import FloorPlansGenerator
from src.domains.ui_screens import UIScreensGenerator

__all__ = [
    "DomainGenerator",
    "FinancialChartsGenerator",
    "FlowchartsGenerator",
    "FloorPlansGenerator",
    "UIScreensGenerator",
    "get_domain",
    "list_domains",
    "register_domain",
]
