"""Loan underwriting agent using Google Gemini."""

import os
import json
from typing import Dict, Any
from dotenv import load_dotenv
from models import LoanApplication, Decision
from pdf_parser import extract_text_from_pdf

load_dotenv()

try:
    import google.generativeai as genai
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False


class PolicyUnderwritingAgent:
    def __init__(self, api_key: str = None):
        if not GOOGLE_AVAILABLE:
            raise ValueError("google-generativeai not installed")
        
        google_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not google_key:
            raise ValueError("GOOGLE_API_KEY not set")
        
        self.api_key = google_key
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        self.policy_text = None
        self.extracted_rules = None
    
    def _call_llm(self, prompt: str, system_prompt: str = None, require_json: bool = False) -> str:
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"
        
        if require_json:
            full_prompt += "\n\nRespond ONLY with valid JSON."
        
        response = self.model.generate_content(
            full_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.1,
                response_mime_type="application/json" if require_json else "text/plain"
            )
        )
        return response.text
    
    def load_policy(self, pdf_path: str) -> str:
        self.policy_text = extract_text_from_pdf(pdf_path)
        return self.policy_text
    
    def extract_policy_rules(self) -> Dict[str, Any]:
        if not self.policy_text:
            raise ValueError("Policy not loaded")
        
        prompt = f"""Extract loan approval policy rules from this document as JSON:

{self.policy_text}

Return JSON with:
- creditScoreRules (min, risk level, DTI limits)
- incomeRequirements (minimum annual income, employment months)
- specialCases (first-time buyers, self-employed)"""

        try:
            content = self._call_llm(prompt=prompt)
            
            if "```json" in content:
                json_start = content.find("```json") + 7
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()
            elif "```" in content:
                json_start = content.find("```") + 3
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()
            
            self.extracted_rules = json.loads(content)
            return self.extracted_rules
        except Exception as e:
            return None
    
    def evaluate_application_from_dict(self, application_data: Dict[str, Any]) -> Decision:
        application = LoanApplication(**application_data)
        return self.evaluate_application(application)
    
    def evaluate_application(self, application: LoanApplication) -> Decision:
        if not self.policy_text:
            raise ValueError("Policy not loaded")
        
        monthly_income = application.annualIncome / 12
        dti_ratio = (application.monthlyDebt / monthly_income) * 100
        
        application_summary = f"""Loan Application:
- Applicant ID: {application.applicantId}
- Amount: ${application.requestedAmount:,.0f}
- Annual Income: ${application.annualIncome:,.0f}
- Monthly Debt: ${application.monthlyDebt:,.0f}
- DTI: {dti_ratio:.2f}%
- Credit Score: {application.creditScore}
- Employment: {application.employmentMonths} months
- First-Time Buyer: {application.isFirstTimeBuyer}
- Self-Employed: {application.isSelfEmployed}"""
        
        decision_prompt = f"""Evaluate this loan application against the policy.

POLICY:
{self.policy_text}

APPLICATION:
{application_summary}

Provide JSON:
{{
  "decision": "approved" or "denied",
  "reasoning": "explanation",
  "riskLevel": "low/medium/high",
  "appliedRules": ["list of rules applied"]
}}"""

        try:
            content = self._call_llm(
                prompt=decision_prompt,
                system_prompt="You are a loan underwriting agent.",
                require_json=True
            )
            
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            decision_data = json.loads(content)
            return Decision(**decision_data)
        
        except Exception as e:
            raise Exception(f"Evaluation failed: {str(e)}")
    
    def process_application(self, pdf_path: str, application_data: Dict[str, Any]) -> Decision:
        self.load_policy(pdf_path)
        try:
            self.extract_policy_rules()
        except:
            pass
        application = LoanApplication(**application_data)
        return self.evaluate_application(application)
