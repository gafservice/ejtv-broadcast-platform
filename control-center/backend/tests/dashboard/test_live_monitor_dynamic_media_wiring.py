"""Static contract for optional Dynamic Media dashboard wiring.

This test does not instantiate application dependencies,
connect to streams, or access SQLite.
"""

import ast
from pathlib import Path


SOURCE = Path("app/dashboard/live_monitor.py")


def _builder():
    tree = ast.parse(SOURCE.read_text())

    for node in tree.body:
        if (
            isinstance(node, ast.FunctionDef)
            and node.name == "build_dashboard_application"
        ):
            return node

    raise AssertionError(
        "build_dashboard_application not found"
    )


def _dynamic_repository_keyword():
    builder = _builder()

    for node in ast.walk(builder):
        if not isinstance(node, ast.Call):
            continue

        if not (
            isinstance(node.func, ast.Name)
            and node.func.id == "DashboardApplication"
        ):
            continue

        for keyword in node.keywords:
            if (
                keyword.arg
                == "dynamic_media_current_state_repository"
            ):
                return keyword.value

    raise AssertionError(
        "DashboardApplication does not receive "
        "dynamic_media_current_state_repository"
    )


def test_live_monitor_declares_dynamic_repository_wiring():
    """The application must receive the optional reader."""

    value = _dynamic_repository_keyword()

    assert isinstance(
        value,
        (ast.Name, ast.IfExp),
    ), (
        "Dynamic repository must be passed as a "
        "named dependency or guarded expression"
    )


def test_live_monitor_dynamic_repository_is_feature_guarded():
    """OFF must not construct the dynamic SQLite repository."""

    builder = _builder()
    value = _dynamic_repository_keyword()

    # Accept either:
    #   repository = ... if settings.dynamic_media_enabled else None
    #   DashboardApplication(repository=... if ... else None)
    #
    # Resolve a named local assignment without executing it.
    if isinstance(value, ast.Name):
        assignments = [
            node
            for node in ast.walk(builder)
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name)
                and target.id == value.id
                for target in node.targets
            )
        ]

        assert len(assignments) == 1, (
            "Expected one local dynamic repository assignment"
        )

        value = assignments[0].value

    assert isinstance(value, ast.IfExp), (
        "Dynamic repository must use explicit conditional "
        "construction"
    )

    condition = ast.unparse(value.test)
    disabled_value = value.orelse

    assert "dynamic_media_enabled" in condition
    assert isinstance(disabled_value, ast.Constant)
    assert disabled_value.value is None

    enabled_expression = ast.unparse(value.body)

    assert (
        "SQLiteDynamicMediaCurrentStateRepository"
        in enabled_expression
    ), (
        "Enabled branch must construct the configured "
        "dynamic repository"
    )
