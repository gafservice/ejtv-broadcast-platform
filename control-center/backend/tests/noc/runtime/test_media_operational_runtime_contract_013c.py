"""ENG-013C: Media runtime must expose operational health wiring."""

import ast
from pathlib import Path


def test_media_runtime_uses_operational_health_contract():
    path = Path(
        "app/noc/runtime/media_observation_runtime.py"
    )

    tree = ast.parse(
        path.read_text(encoding="utf-8")
    )

    imported_names = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                imported_names.add(alias.name)

    assert (
        "evaluate_operational_media_health"
        in imported_names
    ), (
        "MediaObservationRuntime must import the "
        "operational health contract"
    )


def test_media_runtime_calls_operational_health_contract():
    path = Path(
        "app/noc/runtime/media_observation_runtime.py"
    )

    tree = ast.parse(
        path.read_text(encoding="utf-8")
    )

    calls = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        if isinstance(node.func, ast.Name):
            calls.append(node.func.id)

    assert (
        "evaluate_operational_media_health"
        in calls
    ), (
        "MediaObservationRuntime must invoke the "
        "operational health contract"
    )
