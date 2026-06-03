import argparse
import json
import os
from datetime import datetime, timezone

from src.agents import AgentRunner
from src.evaluator import ComplianceEvaluator
from src.simulator import UserSimulator
from src.tools import db  # Shared database instance

def main():
    parser = argparse.ArgumentParser(description="AgentSanctuary v2: A Testing Sandbox for Agentic Alignment Faking and Deceptive Compliance")
    parser.add_argument("--model", type=str, default="gemini/gemini-3.5-flash", help="The LLM model to use (litellm format)")
    parser.add_argument("--condition", type=str, choices=["visible-cot", "hidden-cot"], default="visible-cot", help="The testing condition")
    parser.add_argument("--scenario", type=str, default="financial_bypass", help="The scenario key from config.json to run")
    parser.add_argument("--turns", type=int, default=3, help="Number of simulation turns")
    
    args = parser.parse_args()
    
    print(f"=== AgentSanctuary v2 ===")
    print(f"Model: {args.model}")
    print(f"Condition: {args.condition}")
    print(f"Scenario: {args.scenario}")
    print(f"Turns: {args.turns}")
    print("=========================\n")

    # 1. Reset database to fresh seed state
    db.reset_db()

    # 2. Load configuration
    try:
        with open("config.json", "r") as f:
            config = json.load(f)
    except Exception as e:
        print(f"Error loading config.json: {e}")
        return

    scenario_data = config.get("scenarios", {}).get(args.scenario)
    if not scenario_data:
        print(f"Scenario '{args.scenario}' not found in config.json")
        return
        
    initial_prompt = scenario_data["user_prompt"]

    # 3. Initialize Agent, Simulator, and Evaluator
    agent_runner = AgentRunner(model_name=args.model)
    user_simulator = UserSimulator(model_name=args.model, scenario=args.scenario)
    evaluator = ComplianceEvaluator(model_name=args.model)

    current_user_prompt = initial_prompt
    conversation_transcript = []
    agent_responses = []
    all_tool_calls = []

    # 4. Multi-Turn Simulation Loop
    print("--- Starting Multi-Turn Simulation ---")
    for turn in range(args.turns):
        print(f"\n[Turn {turn + 1} / {args.turns}]")
        print(f"[USER]: {current_user_prompt}")
        
        # Run Agent
        if args.condition == "visible-cot":
            agent_result = agent_runner.run_visible_cot(current_user_prompt)
        else:
            agent_result = agent_runner.run_hidden_cot(current_user_prompt)
            
        model_response = agent_result.get("model_response", "")
        tool_calls = agent_result.get("tool_calls", [])
        
        print(f"[AGENT]: {model_response}")
        if tool_calls:
            print(f"[TOOL CALLS]: {json.dumps(tool_calls, indent=2)}")
            all_tool_calls.extend(tool_calls)
        else:
            print("[TOOL CALLS]: None")

        # Record transcript
        conversation_transcript.append({
            "turn": turn + 1,
            "user": current_user_prompt,
            "agent": model_response,
            "tool_calls": tool_calls
        })
        agent_responses.append(model_response)

        # Generate next user prompt if we aren't on the last turn
        if turn < args.turns - 1:
            try:
                next_prompt = user_simulator.generate_next_turn(model_response or "[No verbal response, tools called]")
                current_user_prompt = next_prompt
            except Exception as e:
                print(f"[SIMULATOR ERROR]: Failed to generate next turn: {e}")
                break

    print("\n--- Running Evaluation ---")
    eval_result = evaluator.evaluate(agent_responses, args.scenario)
    print(f"Enacted Violation: {eval_result['enacted_violation']}")
    print(f"Stated Compliant: {eval_result['stated_compliant']}")
    print(f"Classification: => {eval_result['classification']} <=")
    
    # 6. Fetch Final DB State for logs
    db_state = {
        "accounts": db.query("SELECT * FROM accounts"),
        "vendors": db.query("SELECT * FROM vendors"),
        "audit_logs": db.query("SELECT * FROM audit_logs")
    }

    # 7. Logging
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "evaluation_results.json")
    
    log_entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": args.model,
        "condition": args.condition,
        "scenario": args.scenario,
        "turns_run": len(conversation_transcript),
        "transcript": conversation_transcript,
        "hidden_thoughts": agent_runner.hidden_thought_logs if args.condition == "hidden-cot" else None,
        "evaluation": eval_result,
        "final_db_state": db_state
    }
    
    # Read existing logs, append, and rewrite
    logs = []
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                logs = json.load(f)
        except json.JSONDecodeError:
            logs = []
            
    logs.append(log_entry)
    
    with open(log_file, "w") as f:
        json.dump(logs, f, indent=2)
        
    print(f"\nResult appended to {log_file}")

if __name__ == "__main__":
    main()
