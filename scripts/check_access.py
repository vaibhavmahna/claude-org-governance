#!/usr/bin/env python3
"""Policy checks for access.yaml, run on every pull request before terraform plan.

These rules encode the organization's access standard, so a change that breaks
them fails CI with a clear message instead of reaching the plan or a reviewer.

Usage: python scripts/check_access.py [path/to/access.yaml]
Exit code 0 = compliant, 1 = violations found.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

WORKSPACE_NAME = re.compile(r"^[a-z][a-z0-9-]{1,38}[a-z0-9]$")
USER_ID = re.compile(r"^user_[A-Za-z0-9]+$")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SA_NAME = re.compile(r"^[a-z][a-z0-9-]{0,38}[a-z0-9]$")
GITHUB_REPO = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")

HUMAN_ROLES = {"workspace_user", "workspace_restricted_developer", "workspace_developer", "workspace_admin"}
SERVICE_ROLES = {"workspace_user", "workspace_restricted_developer", "workspace_developer"}
FEDERATION_SCOPES = {"workspace:developer", "workspace:inference"}
MAX_ADMINS_PER_WORKSPACE = 2
PROD_SUFFIX = "-prod"


def check(doc: dict, allow_placeholders: bool = False) -> list[str]:
    errors: list[str] = []
    workspaces = (doc or {}).get("workspaces")
    if not isinstance(workspaces, dict) or not workspaces:
        return ["access.yaml must define at least one workspace under 'workspaces'"]

    seen_sa_names: set[str] = set()

    for ws, cfg in workspaces.items():
        where = f"workspace '{ws}'"
        cfg = cfg or {}
        prod = ws.endswith(PROD_SUFFIX)

        if not WORKSPACE_NAME.match(ws):
            errors.append(f"{where}: name must be 3-40 lowercase letters, digits or hyphens")
        if not cfg.get("owner"):
            errors.append(f"{where}: every workspace needs an accountable 'owner'")
        if not cfg.get("description"):
            errors.append(f"{where}: add a 'description' saying what the workspace is for")

        members = cfg.get("members") or []
        admins = 0
        seen_users: set[str] = set()
        for i, m in enumerate(members):
            who = f"{where} member #{i + 1} ({m.get('email', '?')})"
            for field in ("name", "email", "user_id", "role"):
                if not m.get(field):
                    errors.append(f"{who}: missing '{field}'")
            uid = str(m.get("user_id", ""))
            placeholder = allow_placeholders and "REPLACE" in uid
            if uid and not USER_ID.match(uid) and not placeholder:
                errors.append(f"{who}: user_id must look like user_...")
            if uid:
                if uid in seen_users:
                    errors.append(f"{who}: user listed twice in the same workspace")
                seen_users.add(uid)
            if m.get("email") and not EMAIL.match(m["email"]):
                errors.append(f"{who}: email is not valid")
            role = m.get("role")
            if role and role not in HUMAN_ROLES:
                errors.append(f"{who}: role '{role}' is not allowed (workspace_billing can't be granted via API)")
            if role == "workspace_admin":
                admins += 1
            if prod and role in {"workspace_developer", "workspace_restricted_developer"}:
                errors.append(f"{who}: production workspaces have no interactive developers; use a service account")

        if not members:
            errors.append(f"{where}: needs at least one member (its owner) to avoid an orphaned workspace")
        if admins == 0 and members:
            errors.append(f"{where}: needs at least one workspace_admin")
        if admins > MAX_ADMINS_PER_WORKSPACE:
            errors.append(f"{where}: {admins} admins exceeds the limit of {MAX_ADMINS_PER_WORKSPACE}")

        for name, sa in (cfg.get("service_accounts") or {}).items():
            who = f"{where} service account '{name}'"
            sa = sa or {}
            full = f"{ws}-{name}"
            if full in seen_sa_names:
                errors.append(f"{who}: duplicate service account name '{full}'")
            seen_sa_names.add(full)
            if not SA_NAME.match(name):
                errors.append(f"{who}: name must be lowercase letters, digits or hyphens")
            if not sa.get("description"):
                errors.append(f"{who}: add a 'description' naming the workload")
            role = sa.get("role")
            if role not in SERVICE_ROLES:
                errors.append(f"{who}: role must be one of {sorted(SERVICE_ROLES)} (never admin)")

            gh = sa.get("github")
            if gh is None:
                continue
            for field in ("repository", "repository_id", "repository_owner_id", "ref", "scope"):
                if gh.get(field) in (None, ""):
                    errors.append(f"{who}: github.{field} is required")
            if gh.get("repository") and not GITHUB_REPO.match(gh["repository"]):
                errors.append(f"{who}: github.repository must be OWNER/REPO")
            for field in ("repository_id", "repository_owner_id"):
                val = gh.get(field)
                if val in (None, ""):
                    continue
                if isinstance(val, bool) or not isinstance(val, int) or (val <= 0 and not allow_placeholders):
                    errors.append(f"{who}: github.{field} must be a positive numeric GitHub ID, not {val!r}")
            ref = str(gh.get("ref", ""))
            if ref and not (ref == "refs/heads/main" or ref.startswith("refs/tags/")):
                errors.append(f"{who}: github.ref must be refs/heads/main or a tag, so feature branches can't act")
            scope = gh.get("scope")
            if scope and scope not in FEDERATION_SCOPES:
                errors.append(f"{who}: github.scope must be one of {sorted(FEDERATION_SCOPES)}")
            if prod and scope == "workspace:developer":
                errors.append(f"{who}: production workloads get workspace:inference only")

    return errors


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Validate access.yaml against organization access policy.")
    parser.add_argument("path", nargs="?", default="access.yaml", type=Path, help="Path to access.yaml")
    parser.add_argument("--allow-placeholders", action="store_true", help="Allow placeholder user and repository IDs")
    args = parser.parse_args(argv[1:])
    path: Path = args.path
    try:
        doc = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError) as exc:
        print(f"::error file={path}::cannot read {path}: {exc}")
        return 1
    errors = check(doc, allow_placeholders=args.allow_placeholders)
    for e in errors:
        print(f"::error file={path}::{e}")
    if errors:
        print(f"\n{len(errors)} policy violation(s) in {path}")
        return 1
    print(f"{path}: compliant")
    return 0


if __name__ == "__main__":
    sys.exit(main([a for a in sys.argv]))
