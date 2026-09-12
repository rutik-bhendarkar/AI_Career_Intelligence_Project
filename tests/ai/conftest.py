from __future__ import annotations

import pytest


@pytest.fixture
def settings():
    pytest.importorskip("pandas")
    from ai.common.config import AISettings
    return AISettings.from_environment()


@pytest.fixture
def repository(settings):
    from ai.common.data import CareerDataRepository
    return CareerDataRepository(settings)

