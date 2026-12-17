from types import SimpleNamespace

import pytest

import seed_demo as module


@pytest.fixture
def integration_context(monkeypatch):

    calls = []

    users = {
        "demo-hiker1@example.com": SimpleNamespace(
            id=1,
            profile_image=None,
        )
    }

    trails = [
        SimpleNamespace(id=1)
    ]

    def mock_users():
        calls.append("users")
        return users

    def mock_trails(received_users, images):
        calls.append("trails")

        assert received_users is users

        images.append("trails/test.jpg")

        return trails

    def mock_admin(received_users):
        calls.append("admin")

        assert received_users is users

    def mock_interactions(received_users, received_trails):
        calls.append("interactions")

        assert received_users is users
        assert received_trails is trails

        return {
            "ratings": 12,
            "favorites": 6,
        }

    def mock_comments(received_users, received_trails):
        calls.append("comments")

        assert received_users is users
        assert received_trails is trails

        return 6

    def mock_profiles(received_users):
        calls.append("profiles")

        assert received_users is users

        users[
            "demo-hiker1@example.com"
        ].profile_image = (
            "profiles/demo-avatar-1.png"
        )

        return 1

    monkeypatch.setattr(
        module, "seed_users", mock_users
    )

    monkeypatch.setattr(
        module, "seed_trails", mock_trails
    )

    monkeypatch.setattr(
        module, "seed_admin_requests", mock_admin
    )

    monkeypatch.setattr(
        module, "seed_interactions", mock_interactions
    )

    monkeypatch.setattr(
        module, "seed_comments", mock_comments
    )

    monkeypatch.setattr(
        module, "seed_profiles", mock_profiles
    )

    monkeypatch.setattr(
        module.db.session,
        "commit",
        lambda: calls.append("commit"),
    )

    monkeypatch.setattr(
        module.db.session,
        "rollback",
        lambda: calls.append("rollback"),
    )

    monkeypatch.setattr(
        module,
        "cleanup_images",
        lambda images: calls.append(
            ("cleanup", list(images))
        ),
    )

    return calls


def test_all_modules_connected(integration_context):

    module.seed_demo()

    assert integration_context == [
        "users",
        "trails",
        "admin",
        "interactions",
        "comments",
        "profiles",
        "commit",
    ]


def test_successful_seed_commits(integration_context):

    module.seed_demo()

    assert "commit" in integration_context

    assert "rollback" not in integration_context


def test_failed_seed_rolls_back(
    integration_context,
    monkeypatch,
):

    def fail_comments(*args):
        raise RuntimeError("Test failure")

    monkeypatch.setattr(
        module,
        "seed_comments",
        fail_comments,
    )

    with pytest.raises(RuntimeError):
        module.seed_demo()

    assert "rollback" in integration_context

    assert "commit" not in integration_context


def test_failed_seed_cleans_trail_images(
    integration_context,
    monkeypatch,
):

    def fail_comments(*args):
        raise RuntimeError("Test failure")

    monkeypatch.setattr(
        module,
        "seed_comments",
        fail_comments,
    )

    with pytest.raises(RuntimeError):
        module.seed_demo()

    assert (
        "cleanup",
        ["trails/test.jpg"],
    ) in integration_context


def test_commit_failure_cleans_images(
    integration_context,
    monkeypatch,
):

    def fail_commit():
        raise RuntimeError("Commit failed")

    monkeypatch.setattr(
        module.db.session,
        "commit",
        fail_commit,
    )

    with pytest.raises(RuntimeError):
        module.seed_demo()

    assert "rollback" in integration_context

    assert (
        "cleanup",
        [
            "trails/test.jpg",
            "profiles/demo-avatar-1.png",
        ],
    ) in integration_context


def test_successful_seed_prints_summary(
    integration_context,
    capsys,
):

    module.seed_demo()

    output = capsys.readouterr().out

    assert "DEMO DATA READY" in output
    assert "New ratings: 12" in output
    assert "New favorites: 6" in output
    assert "New comments: 6" in output