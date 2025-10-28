from typing import Optional, List
from pydantic import BaseModel, Field


class LoanApplication(BaseModel):
    applicantId: str
    requestedAmount: float
    annualIncome: float
    monthlyDebt: float
    creditScore: int
    employmentMonths: int
    isFirstTimeBuyer: bool
    isSelfEmployed: bool


class Decision(BaseModel):
    decision: str = Field(..., description="'approved' or 'denied'")
    reasoning: str
    riskLevel: str = Field(..., description="'low', 'medium', or 'high'")
    appliedRules: Optional[List[str]] = None
