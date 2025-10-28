# Quick Start Guide

## Setup (One Time)

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up your API key:**
   ```bash
   cp env_example.txt .env
   # Edit .env and add your Google Gemini API key
   ```

## Running the Agent

### Single Application

```bash
python main.py loan_policy.pdf example_application.json
```

### Batch Processing

```bash
python batch_evaluate.py loan_policy.pdf test_applications.json -o results.json
```

### Example Output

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

## Get a Google Gemini API Key

1. Visit https://aistudio.google.com/api-keys
2. Sign up or log in with your Google account
3. Create a new API key
4. Copy it to your `.env` file

## Alternative: Use Environment Variable

Instead of creating a `.env` file, you can export the key:

```bash
export GOOGLE_API_KEY="your-key-here"
python main.py loan_policy.pdf example_application.json
```
