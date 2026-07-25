class OrderValidationError(Exception):
    """Bad input from the client -- maps to HTTP 400."""


class InventoryError(Exception):
    """Valid request, but stock can't satisfy it -- maps to HTTP 409."""
