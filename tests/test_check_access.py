import copy
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_access import check, main

GOOD = {
    "workspaces": {
        "team-dev": {
            "description": "Dev sandbox",
            "owner": "alice",
            "members": [
                {"name": "Alice", "email": "alice@example.com", "user_id": "user_01Alice", "role": "workspace_admin"},
                {"name": "Bob", "email": "bob@example.com", "user_id": "user_01Bob", "role": "workspace_developer"},
            ],
            "service_accounts": {
                "ci": {
                    "description": "CI",
                    "role": "workspace_developer",
                    "github": {
                        "repository": "acme/app",
                        "repository_id": 123,
                        "repository_owner_id": 456,
                        "ref": "refs/heads/main",
                        "scope": "workspace:developer",
                    },
                }
            },
        },
        "team-prod": {
            "description": "Prod",
            "owner": "alice",
            "members": [
                {"name": "Alice", "email": "alice@example.com", "user_id": "user_01Alice", "role": "workspace_admin"}
            ],
            "service_accounts": {
                "app": {
                    "description": "App",
                    "role": "workspace_user",
                    "github": {
                        "repository": "acme/app",
                        "repository_id": 123,
                        "repository_owner_id": 456,
                        "ref": "refs/tags/v1",
                        "scope": "workspace:inference",
                    },
                }
            },
        },
    }
}


def mutate(fn):
    doc = copy.deepcopy(GOOD)
    fn(doc)
    return check(doc)


def test_good_config_passes():
    assert check(GOOD) == []


def test_repo_access_yaml_is_valid_with_placeholders():
    doc = yaml.safe_load((Path(__file__).resolve().parents[1] / "access.yaml").read_text())
    assert check(doc, allow_placeholders=True) == []


@pytest.mark.parametrize(
    "change, expected",
    [
        (lambda d: d["workspaces"].update({"Bad_Name": d["workspaces"]["team-dev"]}), "name must be"),
        (lambda d: d["workspaces"]["team-dev"].pop("owner"), "owner"),
        (lambda d: d["workspaces"]["team-dev"]["members"][1].update(role="workspace_billing"), "not allowed"),
        (lambda d: d["workspaces"]["team-dev"]["members"][1].update(user_id="bob"), "user_..."),
        (lambda d: d["workspaces"]["team-dev"]["members"].append(dict(d["workspaces"]["team-dev"]["members"][0])), "listed twice"),
        (lambda d: d["workspaces"]["team-dev"]["members"][0].update(role="workspace_user"), "at least one workspace_admin"),
        (
            lambda d: d["workspaces"]["team-dev"]["members"].extend(
                [
                    {"name": f"A{i}", "email": f"a{i}@x.com", "user_id": f"user_A{i}", "role": "workspace_admin"}
                    for i in range(2)
                ]
            ),
            "exceeds the limit",
        ),
        (
            lambda d: d["workspaces"]["team-prod"]["members"].append(
                {"name": "Dev", "email": "d@x.com", "user_id": "user_Dev", "role": "workspace_developer"}
            ),
            "no interactive developers",
        ),
        (lambda d: d["workspaces"]["team-dev"]["service_accounts"]["ci"].update(role="workspace_admin"), "never admin"),
        (lambda d: d["workspaces"]["team-dev"]["service_accounts"]["ci"]["github"].update(ref="refs/heads/feature"), "feature branches"),
        (lambda d: d["workspaces"]["team-dev"]["service_accounts"]["ci"]["github"].update(scope="org:admin"), "github.scope"),
        (lambda d: d["workspaces"]["team-prod"]["service_accounts"]["app"]["github"].update(scope="workspace:developer"), "inference only"),
        (lambda d: d["workspaces"]["team-dev"]["service_accounts"]["ci"]["github"].update(repository_id=0), "numeric GitHub ID"),
        (lambda d: d["workspaces"]["team-dev"]["service_accounts"]["ci"]["github"].update(repository_id="123"), "numeric GitHub ID"),
        (lambda d: d["workspaces"]["team-dev"]["service_accounts"]["ci"]["github"].update(repository_owner_id=True), "numeric GitHub ID"),
        (lambda d: d["workspaces"]["team-dev"]["service_accounts"]["ci"]["github"].update(repository="not a repo"), "OWNER/REPO"),
    ],
)
def test_violations_are_caught(change, expected):
    errors = mutate(change)
    assert any(expected in e for e in errors), errors


def test_empty_document():
    assert check({}) and check(None)


def test_cli_flag_without_path(monkeypatch):
    repo_root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(repo_root)
    assert main(["check_access.py", "--allow-placeholders"]) == 0
