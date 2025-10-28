#!/usr/bin/env python3
import json
import argparse
import sys
from pathlib import Path
from policy_agent import PolicyUnderwritingAgent


def main():
    parser = argparse.ArgumentParser(
        description="Loan underwriting agent - evaluates applications against PDF policies."
    )
    parser.add_argument("policy_pdf", type=str, help="Path to loan policy PDF")
    parser.add_argument("application_json", type=str, help="Path to application JSON")
    parser.add_argument("--output", "-o", type=str, help="Save output to file")
    
    args = parser.parse_args()
    
    if not Path(args.policy_pdf).exists():
        print(f"Error: {args.policy_pdf} not found", file=sys.stderr)
        sys.exit(1)
    if not Path(args.application_json).exists():
        print(f"Error: {args.application_json} not found", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(args.application_json, 'r') as f:
            application_data = json.load(f)
        
        agent = PolicyUnderwritingAgent()
        print("Loading policy document...", file=sys.stderr)
        decision = agent.process_application(args.policy_pdf, application_data)
        output = decision.model_dump_json(indent=2)
        
        if args.output:
            with open(args.output, 'w') as f:
                f.write(output)
            print(f"Saved to {args.output}", file=sys.stderr)
        else:
            print(output)
        sys.exit(0)
    
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
