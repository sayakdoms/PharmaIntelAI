from pydantic import BaseModel, Field
from typing import TypedDict

FIELDS = ('ticker','therapeutic_areas','rd_focus','regulatory_approvals','esg_highlights','revenue','operating_margin','pe_ratio','executive_summary')

class Finding(BaseModel):
    value: str = Field(description='Evidence-backed text, or Not found. Include period, units and currency when applicable.')
    source_ids: list[str] = Field(description='IDs of supplied evidence supporting the value; empty if not found.')

class CompanyFindings(BaseModel):
    ticker: Finding
    therapeutic_areas: Finding
    rd_focus: Finding
    regulatory_approvals: Finding
    esg_highlights: Finding
    revenue: Finding
    operating_margin: Finding
    pe_ratio: Finding
    executive_summary: Finding

class SearchPlan(BaseModel):
    financial: str
    regulatory: str
    esg: str
    products: str

class ResearchState(TypedDict, total=False):
    company: str
    queries: list[str]
    evidence: list[dict]
    findings: CompanyFindings
    warnings: list[str]
    result: dict
