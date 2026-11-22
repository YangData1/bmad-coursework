import pytest

from app import create_app


@pytest.fixture
def app():
    application = create_app({"APP_MODE": "test"})
    yield application
    application.extensions["test_directory"].cleanup()


@pytest.fixture
def client(app):
    return app.test_client()
