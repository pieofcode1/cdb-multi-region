import subprocess

import pytest

import provision


def test_documentdb_plan_does_not_require_cosmos_or_password(monkeypatch, capsys):
    monkeypatch.delenv("DOCUMENTDB_ADMIN_PASSWORD", raising=False)
    monkeypatch.setattr(
        "sys.argv",
        [
            "provision.py",
            "plan",
            "--subscription",
            "subscription-id",
            "--tenant",
            "tenant-id",
            "--documentdb-primary",
            "primary-cluster",
            "--documentdb-replica",
            "replica-cluster",
            "--service",
            "documentdb",
        ],
    )

    provision.main()

    output = capsys.readouterr().out
    assert "az documentdb mongocluster create" in output
    assert "<redacted>" in output
    assert "from-DOCUMENTDB_ADMIN_PASSWORD" not in output
    assert "az cosmosdb" not in output


def test_cosmos_plan_does_not_require_documentdb(monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv",
        [
            "provision.py",
            "plan",
            "--subscription",
            "subscription-id",
            "--tenant",
            "tenant-id",
            "--cosmos-account",
            "cosmos-account",
            "--service",
            "cosmos",
        ],
    )

    provision.main()

    output = capsys.readouterr().out
    assert "az cosmosdb create" in output
    assert "az documentdb" not in output


def test_apply_requires_documentdb_password(monkeypatch):
    monkeypatch.delenv("DOCUMENTDB_ADMIN_PASSWORD", raising=False)
    monkeypatch.setattr(
        "sys.argv",
        [
            "provision.py",
            "apply",
            "--subscription",
            "subscription-id",
            "--tenant",
            "tenant-id",
            "--documentdb-primary",
            "primary-cluster",
            "--documentdb-replica",
            "replica-cluster",
            "--service",
            "documentdb",
        ],
    )
    monkeypatch.setattr(provision.AzureCli, "json", lambda _self, _args: {"tenantId": "tenant-id"})
    monkeypatch.setattr(provision.AzureCli, "run", lambda _self, args, **_kwargs: subprocess.CompletedProcess(args, 0))
    monkeypatch.setattr(provision.AzureCli, "exists", lambda _self, _args: True)

    with pytest.raises(ValueError, match="DOCUMENTDB_ADMIN_PASSWORD"):
        provision.main()


def test_azure_cli_redacts_secret(capsys):
    result = provision.AzureCli(dry_run=True).run(
        ["example", "--password", "top-secret"],
        secret_values=("top-secret",),
    )

    assert isinstance(result, subprocess.CompletedProcess)
    assert "top-secret" not in capsys.readouterr().out


def test_promotion_does_not_require_cosmos_account(monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv",
        [
            "provision.py",
            "promote-documentdb",
            "--subscription",
            "subscription-id",
            "--tenant",
            "tenant-id",
            "--documentdb-primary",
            "primary-cluster",
            "--documentdb-replica",
            "replica-cluster",
        ],
    )

    monkeypatch.setattr(provision.AzureCli, "json", lambda _self, _args: {"tenantId": "tenant-id"})
    monkeypatch.setattr(provision.AzureCli, "run", lambda _self, args, **_kwargs: subprocess.CompletedProcess(args, 0))
    monkeypatch.setattr("builtins.input", lambda _prompt: "")

    provision.main()

    assert "Promotion cancelled" in capsys.readouterr().out