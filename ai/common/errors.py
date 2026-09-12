"""Domain errors suitable for translation by an API layer."""


class AIServiceError(Exception):
    """Base error for AI service failures."""


class ConfigurationError(AIServiceError):
    """Required application configuration is missing or invalid."""


class ArtifactLoadError(AIServiceError):
    """A trusted model artifact could not be loaded."""


class DependencyUnavailableError(AIServiceError):
    """An optional runtime dependency for a requested feature is unavailable."""


class InvalidInputError(AIServiceError):
    """An input is empty, malformed, or unsupported."""


class RoleNotFoundError(AIServiceError):
    """A role is not present in the recovered career-role dataset."""

