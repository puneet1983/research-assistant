import pytest
from server.safety import validate_public_http_url


def test_rejects_file_scheme():
    with pytest.raises(ValueError):
        validate_public_http_url("file:///etc/passwd")


def test_rejects_localhost():
    with pytest.raises(ValueError):
        validate_public_http_url("http://localhost:8000")
