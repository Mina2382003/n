"""
10 Decision Areas — each returns a questionnaire, required data,
formulas applied, decision rule, and output with confidence level.
"""
from .area_01_concept import ConceptFeasibility
from .area_02_location import LocationLease
from .area_03_funding import FundingLegal
from .area_04_kitchen import KitchenDesign
from .area_05_menu import MenuPricing
from .area_06_suppliers import SuppliersInventory
from .area_07_staffing import StaffingLabor
from .area_08_service import ServiceReservations
from .area_09_marketing import MarketingSales
from .area_10_finance import FinanceGrowth

AREAS = {
    1:  ConceptFeasibility,
    2:  LocationLease,
    3:  FundingLegal,
    4:  KitchenDesign,
    5:  MenuPricing,
    6:  SuppliersInventory,
    7:  StaffingLabor,
    8:  ServiceReservations,
    9:  MarketingSales,
    10: FinanceGrowth,
}
