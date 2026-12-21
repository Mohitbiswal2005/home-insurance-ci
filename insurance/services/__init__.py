class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


class BusinessRuleError(Exception):
    pass


__all__ = ["BusinessRuleError", "ConflictError", "NotFoundError"]
