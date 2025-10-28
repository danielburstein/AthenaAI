import json
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
from policy_agent import PolicyUnderwritingAgent
from models import LoanApplication, Decision


MOCK_RESPONSES = {
    "APP_001": {
        "decision": "approved",
        "reasoning": "Credit score of 690 qualifies for medium-risk tier. DTI calculated at 29.65% (below 30% limit). Employment history of 18 months meets the requirement.",
        "riskLevel": "medium",
        "appliedRules": ["Credit Score 650-719", "DTI below 30%", "18 months employment"]
    },
    "APP_002": {
        "decision": "approved",
        "reasoning": "Credit score of 750 qualifies for low-risk tier. DTI is 32.00% (below 40%). Employment of 24 months exceeds minimum.",
        "riskLevel": "low",
        "appliedRules": ["Credit Score >= 720", "DTI below 40%", "Employment verified"]
    },
    "APP_003": {
        "decision": "denied",
        "reasoning": "Credit score 680 (medium-risk) requires 18 months employment, but applicant has only 8 months. Self-employed applicants require 24 months. DTI 40% exceeds 30% limit.",
        "riskLevel": "medium",
        "appliedRules": ["Insufficient employment history", "Self-employed rule violation", "DTI exceeds limit"]
    },
    "APP_004": {
        "decision": "approved",
        "reasoning": "Credit score 730 qualifies for low-risk tier. DTI 30.00% (below 40%). Employment 36 months exceeds 12-month minimum.",
        "riskLevel": "low",
        "appliedRules": ["Credit Score >= 720", "DTI below 40%", "Employment verified"]
    }
}


@pytest.fixture
def policy_agent():
    """Create a PolicyUnderwritingAgent with mocked API."""
    with patch.dict('os.environ', {'GOOGLE_API_KEY': 'test-key'}):
        agent = PolicyUnderwritingAgent(api_key='test-key')
    return agent


@pytest.fixture
def test_applications():
    """Load test applications from JSON."""
    with open('test_applications.json', 'r') as f:
        return json.load(f)


class TestSingleApplication:
    """Tests for single application evaluation."""
    
    def test_load_policy_pdf(self, policy_agent):
        """Test that policy PDF loads successfully."""
        policy_text = policy_agent.load_policy('loan_policy.pdf')
        assert policy_text is not None
        assert len(policy_text) > 0
        assert "Credit Score" in policy_text or "credit" in policy_text.lower()
    
    def test_create_loan_application(self):
        """Test LoanApplication model creation."""
        app = LoanApplication(
            applicantId="TEST_001",
            requestedAmount=250000,
            annualIncome=85000,
            monthlyDebt=2100,
            creditScore=690,
            employmentMonths=18,
            isFirstTimeBuyer=False,
            isSelfEmployed=False
        )
        assert app.applicantId == "TEST_001"
        assert app.creditScore == 690
        assert app.monthlyDebt == 2100
    
    def test_dti_calculation(self, policy_agent):
        """Test DTI ratio calculation logic."""
        policy_agent.load_policy('loan_policy.pdf')
        
        app = LoanApplication(
            applicantId="DTI_TEST",
            requestedAmount=250000,
            annualIncome=85000,
            monthlyDebt=2100,
            creditScore=690,
            employmentMonths=18,
            isFirstTimeBuyer=False,
            isSelfEmployed=False
        )
        
        # DTI = (monthly_debt / monthly_income) * 100
        # = (2100 / (85000/12)) * 100 = (2100 / 7083.33) * 100 = 29.65%
        monthly_income = app.annualIncome / 12
        dti = (app.monthlyDebt / monthly_income) * 100
        
        assert abs(dti - 29.65) < 0.01
        assert dti < 30  # Should be within medium-risk DTI limit
    
    @patch('policy_agent.PolicyUnderwritingAgent._call_llm')
    def test_evaluate_application_approved(self, mock_llm, policy_agent):
        """Test evaluation of an approved application."""
        policy_agent.load_policy('loan_policy.pdf')
        
        # Mock the LLM response
        mock_llm.return_value = json.dumps(MOCK_RESPONSES["APP_001"])
        
        app_data = {
            "applicantId": "APP_001",
            "requestedAmount": 250000,
            "annualIncome": 85000,
            "monthlyDebt": 2100,
            "creditScore": 690,
            "employmentMonths": 18,
            "isFirstTimeBuyer": False,
            "isSelfEmployed": False
        }
        
        decision = policy_agent.evaluate_application_from_dict(app_data)
        
        assert decision.decision.lower() == "approved"
        assert decision.riskLevel == "medium"
        assert "DTI" in decision.reasoning or "29.65" in decision.reasoning
        assert len(decision.appliedRules) > 0
    
    @patch('policy_agent.PolicyUnderwritingAgent._call_llm')
    def test_evaluate_application_denied(self, mock_llm, policy_agent):
        """Test evaluation of a denied application."""
        policy_agent.load_policy('loan_policy.pdf')
        
        # Mock the LLM response for APP_003 (denied)
        mock_llm.return_value = json.dumps(MOCK_RESPONSES["APP_003"])
        
        app_data = {
            "applicantId": "APP_003",
            "requestedAmount": 500000,
            "annualIncome": 120000,
            "monthlyDebt": 4000,
            "creditScore": 680,
            "employmentMonths": 8,
            "isFirstTimeBuyer": False,
            "isSelfEmployed": True
        }
        
        decision = policy_agent.evaluate_application_from_dict(app_data)
        
        assert decision.decision.lower() == "denied"
        assert decision.riskLevel == "medium"
        assert "employment" in decision.reasoning.lower()


class TestBatchEvaluation:
    """Tests for batch application evaluation."""
    
    @patch('policy_agent.PolicyUnderwritingAgent._call_llm')
    def test_batch_evaluate_all_applications(self, mock_llm, policy_agent, test_applications):
        """Test batch evaluation of all test applications."""
        policy_agent.load_policy('loan_policy.pdf')
        
        # Set up mock to return responses based on applicant ID
        def mock_llm_side_effect(prompt, **kwargs):
            for app_id, response in MOCK_RESPONSES.items():
                if app_id in prompt:
                    return json.dumps(response)
            # Default response if ID not found
            return json.dumps(MOCK_RESPONSES["APP_001"])
        
        mock_llm.side_effect = mock_llm_side_effect
        
        results = []
        for app_data in test_applications:
            decision = policy_agent.evaluate_application_from_dict(app_data)
            results.append({
                "application": app_data,
                "decision": decision.model_dump()
            })
        
        assert len(results) == 4
        
        # Verify APP_001 (approved, medium risk)
        assert results[0]["decision"]["decision"].lower() == "approved"
        assert results[0]["decision"]["riskLevel"] == "medium"
        
        # Verify APP_002 (approved, low risk)
        assert results[1]["decision"]["decision"].lower() == "approved"
        assert results[1]["decision"]["riskLevel"] == "low"
        
        # Verify APP_003 (denied, medium risk)
        assert results[2]["decision"]["decision"].lower() == "denied"
        assert results[2]["decision"]["riskLevel"] == "medium"
        
        # Verify APP_004 (approved, low risk)
        assert results[3]["decision"]["decision"].lower() == "approved"
        assert results[3]["decision"]["riskLevel"] == "low"
    
    @patch('policy_agent.PolicyUnderwritingAgent._call_llm')
    def test_decision_model_serialization(self, mock_llm, policy_agent):
        """Test that Decision model serializes to valid JSON."""
        policy_agent.load_policy('loan_policy.pdf')
        
        mock_llm.return_value = json.dumps(MOCK_RESPONSES["APP_001"])
        
        app_data = {
            "applicantId": "APP_001",
            "requestedAmount": 250000,
            "annualIncome": 85000,
            "monthlyDebt": 2100,
            "creditScore": 690,
            "employmentMonths": 18,
            "isFirstTimeBuyer": False,
            "isSelfEmployed": False
        }
        
        decision = policy_agent.evaluate_application_from_dict(app_data)
        
        # Serialize to JSON
        json_output = decision.model_dump_json()
        
        # Deserialize and verify
        parsed = json.loads(json_output)
        assert "decision" in parsed
        assert "reasoning" in parsed
        assert "riskLevel" in parsed
        assert "appliedRules" in parsed


class TestErrorHandling:
    """Tests for error handling and edge cases."""
    
    def test_missing_policy_raises_error(self, policy_agent):
        """Test that evaluating without loading policy raises error."""
        app_data = {
            "applicantId": "TEST",
            "requestedAmount": 100000,
            "annualIncome": 50000,
            "monthlyDebt": 1000,
            "creditScore": 700,
            "employmentMonths": 12,
            "isFirstTimeBuyer": False,
            "isSelfEmployed": False
        }
        
        with pytest.raises(ValueError, match="Policy not loaded"):
            policy_agent.evaluate_application_from_dict(app_data)
    
    def test_invalid_application_data_raises_error(self):
        """Test that invalid application data raises validation error."""
        with pytest.raises(Exception):  # Pydantic validation error
            LoanApplication(
                applicantId="BAD",
                # Missing required fields
                creditScore=700
            )
    
    def test_high_dti_ratio(self, policy_agent):
        """Test application with high DTI ratio."""
        policy_agent.load_policy('loan_policy.pdf')
        
        # DTI = (5000 / (50000/12)) * 100 = 120%
        app = LoanApplication(
            applicantId="HIGH_DTI",
            requestedAmount=100000,
            annualIncome=50000,
            monthlyDebt=5000,
            creditScore=750,
            employmentMonths=24,
            isFirstTimeBuyer=False,
            isSelfEmployed=False
        )
        
        monthly_income = app.annualIncome / 12
        dti = (app.monthlyDebt / monthly_income) * 100
        
        assert dti > 100  # Very high DTI
    
    def test_credit_score_boundaries(self):
        """Test credit score edge cases."""
        # Low credit score
        app_low = LoanApplication(
            applicantId="LOW_SCORE",
            requestedAmount=100000,
            annualIncome=50000,
            monthlyDebt=1000,
            creditScore=649,
            employmentMonths=12,
            isFirstTimeBuyer=False,
            isSelfEmployed=False
        )
        assert app_low.creditScore == 649
        
        # High credit score
        app_high = LoanApplication(
            applicantId="HIGH_SCORE",
            requestedAmount=500000,
            annualIncome=200000,
            monthlyDebt=4000,
            creditScore=850,
            employmentMonths=24,
            isFirstTimeBuyer=False,
            isSelfEmployed=False
        )
        assert app_high.creditScore == 850


class TestIntegration:
    """Integration tests with real policy file."""
    
    def test_policy_file_exists(self):
        """Test that policy PDF exists."""
        assert Path('loan_policy.pdf').exists()
    
    def test_test_applications_file_exists(self):
        """Test that test applications file exists."""
        assert Path('test_applications.json').exists()
    
    def test_test_applications_structure(self):
        """Test that test applications file has correct structure."""
        with open('test_applications.json', 'r') as f:
            apps = json.load(f)
        
        assert isinstance(apps, list)
        assert len(apps) == 4
        
        required_fields = [
            'applicantId', 'requestedAmount', 'annualIncome',
            'monthlyDebt', 'creditScore', 'employmentMonths',
            'isFirstTimeBuyer', 'isSelfEmployed'
        ]
        
        for app in apps:
            for field in required_fields:
                assert field in app, f"Missing field: {field}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
