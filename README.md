# AI Loan Underwriting Agent

An intelligent AI agent that evaluates loan applications against PDF policy documents using Large Language Models (LLMs).

## Overview

This system takes a PDF document containing loan approval guidelines and applies those rules to loan applications to determine approval decisions. It uses Google's Gemini API to:

1. Parse and extract policy rules from PDF documents
2. Evaluate loan applications against the extracted rules
3. Provide structured decisions with detailed reasoning

## Architecture

### Components

1. **PDF Parser** (`pdf_parser.py`): Extracts text content from PDF files using `pdfplumber`
2. **Policy Agent** (`policy_agent.py`): Core agent that uses LLM to interpret policy rules and evaluate applications
3. **Data Models** (`models.py`): Pydantic models for type-safe data structures
4. **CLI Interface** (`main.py`): Command-line interface for running the agent

### Design Decisions

**Why LLM-based approach?**
- **Flexibility**: Can handle natural language policy documents without hardcoded parsers
- **Contextual Understanding**: Interprets complex rules and edge cases
- **Reasoning**: Provides human-readable explanations for decisions
- **Scalability**: Adapts to different policy formats without code changes

**Why Google Gemini?**
- Strong reasoning and analysis capabilities
- JSON mode support for structured outputs
- Free tier availability with generous rate limits
- Well-documented API and excellent for financial decision-making

### Workflow

```
1. Load Policy PDF → Extract Text
2. Parse Policy with LLM → Extract Structured Rules
3. Load Application Data
4. Evaluate Application with LLM → Apply Policy Rules
5. Return Structured Decision (JSON)
```

## Installation

### Prerequisites

- Python 3.8+
- Google Gemini API key ([Get one here](https://aistudio.google.com/api-keys))

### Setup

1. Clone the repository:
```bash
git clone <repo-url>
cd interview
```

2. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env and add your Google Gemini API key
```

## Usage

### Basic Usage

Run the agent with a policy PDF and application JSON:

```bash
python main.py loan_policy.pdf example_application.json
```

### Save Output to File

```bash
python main.py loan_policy.pdf example_application.json -o decision.json
```

### Specify API Key

```bash
python main.py loan_policy.pdf example_application.json --api-key your-gemini-key-here
```

## Input Format

### Loan Application JSON

```json
{
  "applicantId": "APP_001",
  "requestedAmount": 250000,
  "annualIncome": 85000,
  "monthlyDebt": 2100,
  "creditScore": 690,
  "employmentMonths": 18,
  "isFirstTimeBuyer": false,
  "isSelfEmployed": false
}
```

### Output Format

```json
{
  "decision": "approved",
  "reasoning": "Credit score 690 falls in medium-risk category (650-719)\nDebt-to-income ratio: 29.6% (within 30% limit for medium-risk)\nEmployment: 18 months (meets 12-month minimum)",
  "riskLevel": "medium",
  "appliedRules": [
    "Credit score 690 falls in medium-risk category (650-719)",
    "Debt-to-income ratio 29.6% is below the 30% threshold for medium-risk"
  ]
}
```

## Example

Given the policy and application:

**Policy (from loan_policy.pdf):**
- Credit Score >= 720: Low risk (approve if DTI < 40%)
- Credit Score 650-719: Medium risk (approve if DTI < 30%)
- Minimum annual income: $35,000
- Must be employed for at least 12 months

**Application:**
```json
{
  "creditScore": 690,
  "annualIncome": 85000,
  "monthlyDebt": 2100
}
```

**Output:**
```json
{
  "decision": "approved",
  "reasoning": "Applicant qualifies under medium-risk criteria with DTI of 29.6%",
  "appliedRules": [
    "Credit score 690 falls in medium-risk category (650-719)",
    "Debt-to-income ratio 29.6% is below the 30% threshold for medium-risk"
  ],
  "riskLevel": "medium"
}
```

## Testing

### Unit Tests

Comprehensive unit tests with mocked Gemini API calls (no API costs). Tests cover:
- Policy PDF loading
- Single and batch application evaluation
- DTI ratio calculations
- Risk level classification
- Decision serialization
- Error handling and edge cases

Install pytest (if not already installed):
```bash
pip install pytest
```

Run all tests:
```bash
pytest test_underwriting.py -v
```

Run specific test class:
```bash
pytest test_underwriting.py::TestSingleApplication -v
```

Run with coverage:
```bash
pip install pytest-cov
pytest test_underwriting.py --cov=. --cov-report=html
```

### Integration Testing

Test with the provided example application:
```bash
python main.py loan_policy.pdf example_application.json
```

Test batch evaluation with multiple applications:
```bash
python batch_evaluate.py loan_policy.pdf test_applications.json -o batch_results.json
```

View results:
```bash
cat batch_results.json
```

### Test Coverage

- **14 unit tests** covering all core functionality
- **Mocked LLM** responses prevent API calls during testing
- **Real files** (`loan_policy.pdf`, `test_applications.json`) used for integration validation
- **Expected outputs** based on actual Gemini evaluations

## Tools Used

- **Python 3**: Core language
- **pdfplumber**: PDF text extraction
- **Google Gemini API**: LLM for policy interpretation and decision-making
- **Pydantic**: Type-safe data validation and serialization
- **python-dotenv**: Environment variable management
- **pytest**: Unit testing framework

## Thought Process

### Why This Approach?

1. **PDF Parsing Challenge**: PDFs have complex layouts. Using `pdfplumber` extracts text reliably while preserving structure.

2. **LLM for Rule Extraction**: Instead of hardcoding parsers for specific rule formats, the LLM can understand natural language policy documents. This makes the agent flexible and adaptable.

3. **Decision Making**: The LLM evaluates applications contextually, handling edge cases and special conditions that would be difficult to hardcode.

### Key Design Decisions

- **Hybrid Approach**: We extract structured rules for caching/preprocessing but also use LLM for evaluation to ensure accuracy
- **JSON Mode**: Using Gemini's structured output ensures consistent, parseable responses
- **Type Safety**: Pydantic models catch errors early and provide clear validation

## Potential Future Improvements

### Short-term
1. **Caching**: Cache extracted rules to avoid re-parsing on every application
2. **Batch Processing**: Support evaluating multiple applications in one call
3. **Custom Prompts**: Allow users to customize the evaluation logic via prompts

### Medium-term
4. **Rule Validation**: Add validation to ensure extracted rules match expected formats
5. **Decision Logging**: Track all decisions for audit and training
6. **Confidence Scores**: Add confidence metrics to decisions

### Long-term
7. **Fine-tuning**: Train a dedicated underwriting model on historical decisions
8. **Multi-document Support**: Handle policies split across multiple PDFs
9. **Rule Compilation**: Automatically compile LLM-extracted rules into executable code
10. **Interactive Debugging**: CLI tool to step through decision logic
11. **Performance Optimization**: Reduce latency through parallel processing

## Challenges & Considerations

### Accuracy & Reliability
- **Challenge**: LLMs may misinterpret policy rules or make inconsistent decisions
- **Mitigation**: 
  - Use Gemini 2.0 Flash for high reliability
  - Temperature set to 0.1 for consistency
  - Structured JSON output with validation
  - Include full policy text in decision prompts

### Cost Management
- **Challenge**: API calls have costs
- **Mitigation**:
  - Google Gemini offers a free tier with generous rate limits
  - Cache extracted rules (implemented)
  - Batch processing to reduce API calls

### Edge Cases
- **Challenge**: Handling ambiguous or conflicting policy rules
- **Mitigation**:
  - Detailed reasoning in prompts
  - Full policy context provided to LLM
  - Returns applied rules for transparency

### PDF Quality
- **Challenge**: Poorly formatted or scanned PDFs
- **Mitigation**:
  - Use pdfplumber for robust text extraction
  - Error handling for extraction failures
  - Could add OCR support for scanned documents (future improvement)

## Running the Code

### Quick Start

```bash
# Set up environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Set API key
export GOOGLE_API_KEY="your-key-here"

# Run on example
python main.py loan_policy.pdf example_application.json
```

### Using as a Library

```python
from policy_agent import PolicyUnderwritingAgent
from models import LoanApplication

# Initialize agent
agent = PolicyUnderwritingAgent()

# Load policy
agent.load_policy("loan_policy.pdf")

# Create application
app = LoanApplication(
    applicantId="APP_001",
    requestedAmount=250000,
    annualIncome=85000,
    monthlyDebt=2100,
    creditScore=690,
    employmentMonths=18,
    isFirstTimeBuyer=False,
    isSelfEmployed=False
)

# Evaluate
decision = agent.evaluate_application(app)
print(decision)
```

## License

This project is created as part of an Athena Financial Services interview assignment.
