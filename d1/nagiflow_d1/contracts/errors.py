"""Stable errors shared by the host and its module contracts."""


class CommandError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)
