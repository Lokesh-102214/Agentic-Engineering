.PHONY: install playground

install:
	uv sync --all-extras

playground:
	uvx google-agents-cli playground

serve:
	uv run python expense_agent/fast_api_app.py

generate-traces:
	uv run python tests/eval/generate_traces.py

grade:
	uv run python -c "from dotenv import load_dotenv; import os, sys, subprocess; load_dotenv(); sys.exit(subprocess.run(['uvx', 'google-agents-cli', 'eval', 'grade', '--traces', 'artifacts/traces/generated_traces.json', '--config', 'tests/eval/eval_config.yaml']).returncode)"
