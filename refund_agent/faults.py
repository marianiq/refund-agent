"""Fault injection: make a tool fail for one run only, to test the agent's robustness."""

from contextlib import contextmanager
from contextvars import ContextVar

_failing: ContextVar[frozenset[str]] = ContextVar("failing_tools", default=frozenset())


def is_failing(tool_name: str) -> bool:
    """Tell whether a tool must fail in the current run.

    Args:
        tool_name: Name of the tool, e.g. "check_refund_eligibility".

    Returns:
        True only inside a failing_tools(...) block naming this tool.
    """
    return tool_name in _failing.get()


@contextmanager
def failing_tools(names):
    """Make the named tools fail inside the block, then restore the previous state.

    Args:
        names: Tool names to break, e.g. ["check_refund_eligibility"].
    """
    token = _failing.set(frozenset(names))
    try:
        yield
    finally:
        _failing.reset(token)