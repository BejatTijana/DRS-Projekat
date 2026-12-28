from unittest.mock import patch
from subprocess import CompletedProcess, TimeoutExpired

from tests.test_interactions import (
    client,
    test_data,
    admin_headers,
    hiker_headers,
    author_headers
)


def test_report_requires_login(client):
    response = client.get("/api/admin/report")

    assert response.status_code == 401


def test_hiker_cannot_download_report(
    client, hiker_headers
):
    response = client.get(
        "/api/admin/report",
        headers=hiker_headers
    )

    assert response.status_code == 403


def test_author_cannot_download_report(
    client, author_headers
):
    response = client.get(
        "/api/admin/report",
        headers=author_headers
    )

    assert response.status_code == 403


def test_admin_can_download_report(
    client, admin_headers
):
    with patch(
        "routes.admin_routes.subprocess.run"
    ) as worker:

        worker.return_value = CompletedProcess(
            args=[],
            returncode=0,
            stdout=b"%PDF-1.4 test report",
            stderr=b""
        )

        response = client.get(
            "/api/admin/report",
            headers=admin_headers
        )

        assert response.status_code == 200
        assert response.mimetype == "application/pdf"

        worker.assert_called_once()


def test_report_filename(
    client, admin_headers
):
    with patch(
        "routes.admin_routes.subprocess.run"
    ) as worker:

        worker.return_value = CompletedProcess(
            args=[],
            returncode=0,
            stdout=b"%PDF-1.4 test report",
            stderr=b""
        )

        response = client.get(
            "/api/admin/report",
            headers=admin_headers
        )

        assert "TRAG-izvjestaj.pdf" in (
            response.headers["Content-Disposition"]
        )


def test_report_invalid_output(
    client, admin_headers
):
    with patch(
        "routes.admin_routes.subprocess.run"
    ) as worker:

        worker.return_value = CompletedProcess(
            args=[],
            returncode=0,
            stdout=b"Invalid document",
            stderr=b""
        )

        response = client.get(
            "/api/admin/report",
            headers=admin_headers
        )

        assert response.status_code == 503


def test_report_worker_timeout(
    client, admin_headers
):
    with patch(
        "routes.admin_routes.subprocess.run"
    ) as worker:

        worker.side_effect = TimeoutExpired(
            cmd="report_worker.py",
            timeout=30
        )

        response = client.get(
            "/api/admin/report",
            headers=admin_headers
        )

        assert response.status_code == 503


def test_report_worker_failure(
    client, admin_headers
):
    with patch(
        "routes.admin_routes.subprocess.run"
    ) as worker:

        worker.side_effect = OSError(
            "Worker unavailable"
        )

        response = client.get(
            "/api/admin/report",
            headers=admin_headers
        )

        assert response.status_code == 503


def test_real_pdf_generation(
    client, admin_headers
):
    response = client.get(
        "/api/admin/report",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.data.startswith(b"%PDF")
    assert len(response.data) > 1000
    assert b"%%EOF" in response.data