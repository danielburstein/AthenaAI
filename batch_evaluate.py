#!/usr/bin/env python3
import json
import argparse
import sys
from pathlib import Path
from policy_agent import PolicyUnderwritingAgent


def main():
    parser = argparse.ArgumentParser(description="Batch evaluate loan applications.")
    parser.add_argument("policy_pdf", type=str, help="Path to policy PDF")
    parser.add_argument("applications_json", type=str, help="Path to applications JSON array")
    parser.add_argument("--output", "-o", type=str, help="Output file (default: batch_results.json)")
    
    args = parser.parse_args()
    
    if not Path(args.policy_pdf).exists():
        print(f"Error: {args.policy_pdf} not found", file=sys.stderr)
        sys.exit(1)
    if not Path(args.applications_json).exists():
        print(f"Error: {args.applications_json} not found", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(args.applications_json, 'r') as f:
            applications = json.load(f)
        
        if not isinstance(applications, list):
            print("Error: applications_json must be a JSON array", file=sys.stderr)
            sys.exit(1)
        
        agent = PolicyUnderwritingAgent()
        print("Loading policy document...", file=sys.stderr)
        agent.load_policy(args.policy_pdf)
        
        results = []
        for i, app_data in enumerate(applications, 1):
            app_id = app_data.get('applicantId', 'Unknown')
            print(f"Processing {i}/{len(applications)}: {app_id}...", file=sys.stderr)
            decision = agent.evaluate_application_from_dict(app_data)
            results.append({"application": app_data, "decision": decision.model_dump()})
        
        output_path = args.output or "batch_results.json"
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"Saved {len(applications)} results to {output_path}", file=sys.stderr)
        sys.exit(0)
    
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
