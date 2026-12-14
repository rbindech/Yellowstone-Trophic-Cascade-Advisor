#!/usr/bin/env bash
# Usage: ./run.sh setup | test | eval | web | cli <args> | export
set -e
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
case "$1" in
  setup)  $PY -m venv .venv && .venv/bin/pip install -r requirements.txt ;;
  test)   ${VENV:-.venv/bin/python} -m unittest discover -s tests -v ;;
  eval)   ${VENV:-.venv/bin/python} evaluation/run_evaluation.py && ${VENV:-.venv/bin/python} evaluation/benchmark.py ;;
  web)    ${VENV:-.venv/bin/python} -m app.web "${@:2}" ;;
  cli)    ${VENV:-.venv/bin/python} -m app.cli "${@:2}" ;;
  export) ${VENV:-.venv/bin/python} -m kb.export ;;
  *) echo "usage: ./run.sh setup|test|eval|web|cli <args>|export"; exit 1 ;;
esac
