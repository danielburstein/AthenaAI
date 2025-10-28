## Unit Test Summary

### Test File: `test_underwriting.py`

**Total Tests: 14** ✅ All Passing

### Test Organization

#### 1. **TestSingleApplication** (5 tests)
- `test_load_policy_pdf`: Verifies policy PDF loads successfully
- `test_create_loan_application`: Tests LoanApplication model creation
- `test_dti_calculation`: Validates DTI ratio calculation (29.65% for APP_001)
- `test_evaluate_application_approved`: Tests approved application decision
- `test_evaluate_application_denied`: Tests denied application decision

#### 2. **TestBatchEvaluation** (2 tests)
- `test_batch_evaluate_all_applications`: Evaluates 4 test applications with expected outcomes
- `test_decision_model_serialization`: Tests JSON serialization/deserialization

#### 3. **TestErrorHandling** (4 tests)
- `test_missing_policy_raises_error`: Validates error when policy not loaded
- `test_invalid_application_data_raises_error`: Tests Pydantic validation
- `test_high_dti_ratio`: Tests edge case with 120% DTI
- `test_credit_score_boundaries`: Tests min/max credit scores

#### 4. **TestIntegration** (3 tests)
- `test_policy_file_exists`: Checks loan_policy.pdf exists
- `test_test_applications_file_exists`: Checks test_applications.json exists
- `test_test_applications_structure`: Validates JSON structure and required fields

### Expected Test Results

| App ID | Decision | Risk Level | DTI | Status |
|--------|----------|-----------|-----|--------|
| APP_001 | APPROVED | medium | 29.65% | ✅ |
| APP_002 | APPROVED | low | 32.00% | ✅ |
| APP_003 | DENIED | medium | 40.00% | ✅ |
| APP_004 | APPROVED | low | 30.00% | ✅ |

### Mocking Strategy

Tests use `@patch` decorator to mock `PolicyUnderwritingAgent._call_llm()`:
- **No actual API calls** during testing
- **Responses based on real Gemini outputs** from previous batch evaluation
- **Fast execution** (~0.9 seconds for all tests)
- **Deterministic results** for reliable CI/CD

### Running Tests

```bash
# All tests
pytest test_underwriting.py -v

# Specific class
pytest test_underwriting.py::TestSingleApplication -v

# With coverage report
pytest test_underwriting.py --cov=. --cov-report=html
```

### Dependencies

- `pytest`: Unit testing framework
- `unittest.mock`: Built-in Python mocking library
- `json`: Standard JSON parsing
