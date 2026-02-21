# -*- coding: utf-8 -*-
import sys
import requests
import json
import os
import argparse
from dotenv import load_dotenv

# Load CORTEX_HOME and CORTEX_PORT from the project's .env file
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

def main():
    """The main function for the aiac CLI."""
    parser = argparse.ArgumentParser(
        description="Agentic Cortex (aiac) CLI - v4.3",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""-----------------------------------------------------------------------
                           Agentic Cortex (aiac) Sage Guide
-----------------------------------------------------------------------

Dispatch tasks to autonomous agents or run predefined workflows.

Usage:
  aiac [-a <agent_name> | -w <workflow_name>] "<task_description>" [-c '{"key": "value"}']

Arguments:
  -a, --agent <agent_name>      Specify the agent to run (e.g., Coder, Architect).
  -w, --workflow <workflow_name>  Specify the workflow to run.
  <task_description>            The main goal or instruction for the task.
  -c, --context '<json_string>'   (Optional) Provide extra context as a JSON string.
                                  Use this to pass file paths, flags, or other data.
                                  e.g., -c '{"file_path": "src/main.py"}'

-----------------------------------------------------------------------
                         Available Workflows
-----------------------------------------------------------------------
* bench: Run a benchmark or performance analysis.
* brain: Use the support agent for general queries and brainstorming.
* code:  Generate new code based on a description.
* fast:  Generate code quickly, with a focus on speed over quality.
* fix:   Fix a bug or resolve an issue in existing code.
* map:   Analyze the codebase and create an architectural map.
* safe:  Run a security audit or vulnerability scan.
* vibe:  Generate code with a specific style or 'vibe'.

-----------------------------------------------------------------------
                               Examples
-----------------------------------------------------------------------
# Run the 'fix' workflow to solve a bug
aiac -w fix "The login button is not responsive on mobile devices."

# Have the 'Coder' agent create a new feature
aiac -a Coder "Implement a function to export user data to a CSV file."

# Ask the 'Architect' to analyze a specific file
aiac -w map "Analyze the database schema and generate a diagram." -c '{"file_path": "server/db/schema.prisma"}'

# Get help from the support agent
aiac -w brain "What's the best way to add authentication to a React app?"
"""
    )

    # Use a mutually exclusive group to ensure either agent or workflow is chosen, but not both.
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "-a", "--agent",
        dest="agent_name",
        help="The name of the agent to run (e.g., 'Coder')."
    )
    group.add_argument(
        "-w", "--workflow",
        dest="workflow_name",
        help="The name of the workflow to run (e.g., 'fix', 'map')."
    )

    parser.add_argument(
        "task",
        metavar="<task>",
        nargs='?',
        default="No task description provided.",
        help="The task description for the agent or workflow."
    )
    parser.add_argument(
        "-c", "--context",
        metavar="<json_string>",
        dest="context_json",
        help="A JSON string to be passed as the context. May include file paths or other data."
    )

    args = parser.parse_args()

    # --- Prepare Context ---
    context = {
        "project_path": os.getcwd()
    }

    if args.context_json:
        try:
            extra_context = json.loads(args.context_json)
            context.update(extra_context)
            print("Merged custom context.")
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON string for --context. Use single quotes around the JSON.")
            sys.exit(1)

    # --- Dispatch to Kernel ---
    port = os.getenv("CORTEX_PORT", "8888")
    kernel_url = f"http://localhost:{port}/run/agent"

    # The agent_name in the payload is the one that will run, but we also pass the workflow
    # name if provided, now that the kernel supports it.
    payload = {
        "agent_name": args.agent_name if args.agent_name else (args.workflow_name or "Kernel"),
        "workflow": args.workflow_name,
        "task": args.task,
        "context": context
    }

    run_name = args.workflow_name or args.agent_name
    print(f"\n>> Dispatching task to '{run_name}' via Agentic Cortex...")
    try:
        response = requests.post(kernel_url, json=payload, timeout=30)
        if response.status_code == 200:
            print(f"Kernel Accepted Task. Execution ID: {response.json().get('execution_id')}")
            print("   (Note: This is an async task. Monitor kernel logs or dashboard for progress.)")
        else:
            print(f"Kernel Error ({response.status_code}): {response.text}")
    except requests.RequestException as e:
        print(f"Failed to reach Kernel: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


if __name__ == "__main__":
    main()
