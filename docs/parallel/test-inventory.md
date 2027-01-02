# Test inventory

Baseline `caf5fb63cc7f546c77072e76631d86d7ad40d736` had 22 backend test files. The candidate keeps every one of those files.

Modified baseline files removed no `test_` function: `test_beast_class.py`, `test_diamond_elite.py`, `test_layout.py`, `test_nvidia.py`, `test_orchestrator_flows.py`, `test_policy_engine.py`, `test_supreme.py`, `test_universal.py`.

The candidate adds backend test files. CI still runs `pytest -v` with no collection filter that drops the baseline files. No baseline test was quarantined.
