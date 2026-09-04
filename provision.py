"""Provision regional Azure Cosmos DB and Azure DocumentDB demo resources."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import uuid
from dataclasses import dataclass
from typing import Sequence

from dotenv import load_dotenv

__all__ = ["main"]

load_dotenv()


@dataclass(frozen=True)
class ProvisionSettings:
    subscription: str
    tenant: str
    resource_group: str
    primary_region: str
    secondary_region: str
    cosmos_account: str
    documentdb_primary: str
    documentdb_replica: str
    documentdb_admin: str
    client_ip: str | None
    principal_id: str | None


class AzureCli:
    """Small Azure CLI adapter with command redaction and dry-run support."""

    def __init__(self, dry_run: bool) -> None:
        self.dry_run = dry_run

    def run(
        self,
        args: Sequence[str],
        *,
        secret_values: Sequence[str] = (),
        check: bool = True,
        capture: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        command = ["az", *args]
        display = " ".join(command)
        for secret in secret_values:
            if secret:
                display = display.replace(secret, "<redacted>")
        print(f"$ {display}")
        if self.dry_run:
            return subprocess.CompletedProcess(command, 0, "", "")
        return subprocess.run(
            command,
            check=check,
            capture_output=capture,
            text=True,
        )

    def exists(self, args: Sequence[str]) -> bool:
        if self.dry_run:
            return False
        result = self.run(args, check=False, capture=True)
        return result.returncode == 0

    def json(self, args: Sequence[str]) -> object:
        result = self.run([*args, "--output", "json"], capture=True)
        return json.loads(result.stdout)


def _settings(args: argparse.Namespace) -> ProvisionSettings:
    return ProvisionSettings(
        subscription=args.subscription or "",
        tenant=args.tenant or "",
        resource_group=args.resource_group,
        primary_region=args.primary_region,
        secondary_region=args.secondary_region,
        cosmos_account=args.cosmos_account or "",
        documentdb_primary=args.documentdb_primary or "",
        documentdb_replica=args.documentdb_replica or "",
        documentdb_admin=args.documentdb_admin,
        client_ip=args.client_ip,
        principal_id=args.principal_id,
    )


def _validate_args(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    required = {
        "subscription": args.subscription,
        "tenant": args.tenant,
    }
    if args.action != "promote-documentdb" and args.service in ("all", "cosmos"):
        required["cosmos-account"] = args.cosmos_account
    if args.service in ("all", "documentdb") or args.action == "promote-documentdb":
        required["documentdb-primary"] = args.documentdb_primary
        required["documentdb-replica"] = args.documentdb_replica
    missing = [f"--{name}" for name, value in required.items() if not value]
    if missing:
        parser.error(f"the following arguments are required: {', '.join(missing)}")


def _verify_account(cli: AzureCli, settings: ProvisionSettings) -> None:
    if cli.dry_run:
        cli.run(["account", "show", "--subscription", settings.subscription])
        return
    account = cli.json(["account", "show", "--subscription", settings.subscription])
    if not isinstance(account, dict):
        raise RuntimeError("Azure CLI returned an invalid account response")
    actual_tenant = account.get("tenantId")
    if actual_tenant != settings.tenant:
        raise RuntimeError(
            f"Azure CLI tenant mismatch: expected {settings.tenant}, got {actual_tenant}"
        )
    cli.run(["account", "set", "--subscription", settings.subscription])


def _ensure_resource_group(cli: AzureCli, settings: ProvisionSettings) -> None:
    if cli.exists(["group", "show", "--name", settings.resource_group]):
        print(f"Resource group {settings.resource_group} already exists.")
        return
    cli.run(
        [
            "group",
            "create",
            "--name",
            settings.resource_group,
            "--location",
            settings.primary_region,
        ]
    )


def _provision_cosmos(cli: AzureCli, settings: ProvisionSettings) -> None:
    print("\nProvisioning Azure Cosmos DB for NoSQL (active-active)...")
    if not cli.exists(
        [
            "cosmosdb",
            "show",
            "--name",
            settings.cosmos_account,
            "--resource-group",
            settings.resource_group,
        ]
    ):
        cli.run(
            [
                "cosmosdb",
                "create",
                "--name",
                settings.cosmos_account,
                "--resource-group",
                settings.resource_group,
                "--locations",
                f"regionName={settings.primary_region}",
                "failoverPriority=0",
                "isZoneRedundant=False",
                f"regionName={settings.secondary_region}",
                "failoverPriority=1",
                "isZoneRedundant=False",
                "--enable-multiple-write-locations",
                "true",
                "--default-consistency-level",
                "Session",
            ]
        )
    else:
        print(f"Cosmos DB account {settings.cosmos_account} already exists.")

    database_args = [
        "cosmosdb",
        "sql",
        "database",
        "show",
        "--account-name",
        settings.cosmos_account,
        "--resource-group",
        settings.resource_group,
        "--name",
        "MultiRegionDemo",
    ]
    if not cli.exists(database_args):
        cli.run(
            [
            "cosmosdb",
            "sql",
            "database",
            "create",
            "--account-name",
            settings.cosmos_account,
            "--resource-group",
            settings.resource_group,
            "--name",
            "MultiRegionDemo",
            ]
        )
    else:
        print("Cosmos DB database MultiRegionDemo already exists.")

    container_args = [
        "cosmosdb",
        "sql",
        "container",
        "show",
        "--account-name",
        settings.cosmos_account,
        "--resource-group",
        settings.resource_group,
        "--database-name",
        "MultiRegionDemo",
        "--name",
        "Orders",
    ]
    if not cli.exists(container_args):
        cli.run(
            [
            "cosmosdb",
            "sql",
            "container",
            "create",
            "--account-name",
            settings.cosmos_account,
            "--resource-group",
            settings.resource_group,
            "--database-name",
            "MultiRegionDemo",
            "--name",
            "Orders",
            "--partition-key-path",
            "/regionId",
            "--throughput",
            "400",
            ]
        )
    else:
        print("Cosmos DB container Orders already exists.")
    if settings.principal_id:
        assignment_id = str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{settings.cosmos_account}:{settings.principal_id}:data-contributor",
            )
        )
        assignment_args = [
            "cosmosdb",
            "sql",
            "role",
            "assignment",
            "show",
            "--account-name",
            settings.cosmos_account,
            "--resource-group",
            settings.resource_group,
            "--role-assignment-id",
            assignment_id,
        ]
        if not cli.exists(assignment_args):
            cli.run(
                [
                "cosmosdb",
                "sql",
                "role",
                "assignment",
                "create",
                "--account-name",
                settings.cosmos_account,
                "--resource-group",
                settings.resource_group,
                "--scope",
                "/",
                "--principal-id",
                settings.principal_id,
                "--role-definition-id",
                "00000000-0000-0000-0000-000000000002",
                "--role-assignment-id",
                assignment_id,
                ]
            )
        else:
            print(f"Cosmos DB role assignment {assignment_id} already exists.")


def _firewall_cluster(
    cli: AzureCli,
    settings: ProvisionSettings,
    cluster_name: str,
) -> None:
    if not settings.client_ip:
        return
    cli.run(
        [
            "documentdb",
            "mongocluster",
            "firewall-rule",
            "create",
            "--name",
            "demo-client",
            "--cluster-name",
            cluster_name,
            "--resource-group",
            settings.resource_group,
            "--start-ip-address",
            settings.client_ip,
            "--end-ip-address",
            settings.client_ip,
        ]
    )


def _provision_documentdb(cli: AzureCli, settings: ProvisionSettings) -> None:
    print("\nProvisioning Azure DocumentDB (active-passive)...")
    password = os.getenv("DOCUMENTDB_ADMIN_PASSWORD")
    if not password:
        if cli.dry_run:
            password = "<from-DOCUMENTDB_ADMIN_PASSWORD>"
        else:
            raise ValueError("Set DOCUMENTDB_ADMIN_PASSWORD before applying DocumentDB resources")

    cli.run(["extension", "add", "--name", "documentdb", "--upgrade"])
    if not cli.exists(
        [
            "documentdb",
            "mongocluster",
            "show",
            "--name",
            settings.documentdb_primary,
            "--resource-group",
            settings.resource_group,
        ]
    ):
        cli.run(
            [
                "documentdb",
                "mongocluster",
                "create",
                "--name",
                settings.documentdb_primary,
                "--resource-group",
                settings.resource_group,
                "--location",
                settings.primary_region,
                "--admin-user",
                settings.documentdb_admin,
                "--admin-password",
                password,
                "--server-version",
                "8.0",
                "--tier",
                "M30",
                "--storage-size",
                "128",
                "--storage-type",
                "PremiumSSDv2",
                "--shard-count",
                "1",
                "--high-availability",
                "Disabled",
                "--auth-allowed-modes",
                "NativeAuth",
                "--public-network-access",
                "Enabled",
                "--preview-features",
                "GeoReplicas",
                "--no-wait",
            ],
            secret_values=(password,),
        )
        cli.run(
            [
                "documentdb",
                "mongocluster",
                "wait",
                "--name",
                settings.documentdb_primary,
                "--resource-group",
                settings.resource_group,
                "--created",
            ]
        )
    else:
        print(f"DocumentDB cluster {settings.documentdb_primary} already exists.")
    _firewall_cluster(cli, settings, settings.documentdb_primary)

    if not cli.exists(
        [
            "documentdb",
            "mongocluster",
            "show",
            "--name",
            settings.documentdb_replica,
            "--resource-group",
            settings.resource_group,
        ]
    ):
        cli.run(
            [
                "documentdb",
                "mongocluster",
                "replica",
                "create",
                "--name",
                settings.documentdb_replica,
                "--resource-group",
                settings.resource_group,
                "--location",
                settings.secondary_region,
                "--source-cluster",
                settings.documentdb_primary,
                "--no-wait",
            ]
        )
        cli.run(
            [
                "documentdb",
                "mongocluster",
                "wait",
                "--name",
                settings.documentdb_replica,
                "--resource-group",
                settings.resource_group,
                "--created",
            ]
        )
    else:
        print(f"DocumentDB replica {settings.documentdb_replica} already exists.")
    _firewall_cluster(cli, settings, settings.documentdb_replica)


def _promote_documentdb(cli: AzureCli, settings: ProvisionSettings) -> None:
    if not cli.dry_run and input(
        "Promote the DocumentDB replica? This reverses write roles and may lose unreplicated data [type PROMOTE]: "
    ).strip() != "PROMOTE":
        print("Promotion cancelled.")
        return
    cli.run(
        [
            "documentdb",
            "mongocluster",
            "replica",
            "promote",
            "--name",
            settings.documentdb_replica,
            "--resource-group",
            settings.resource_group,
            "--source-cluster",
            settings.documentdb_primary,
            "--mode",
            "Switchover",
            "--promote-option",
            "Forced",
            "--yes",
        ]
    )


def _show_status(cli: AzureCli, settings: ProvisionSettings, service: str) -> None:
    if service in ("all", "cosmos"):
        cli.run(
            [
            "cosmosdb",
            "show",
            "--name",
            settings.cosmos_account,
            "--resource-group",
            settings.resource_group,
            "--query",
            "{name:name,multiWrite:enableMultipleWriteLocations,locations:locations[].locationName}",
            "--output",
            "table",
            ]
        )
    if service in ("all", "documentdb"):
        cli.run(
            [
            "documentdb",
            "mongocluster",
            "replica",
            "list",
            "--source-cluster",
            settings.documentdb_primary,
            "--resource-group",
            settings.resource_group,
            "--output",
            "table",
            ]
        )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "apply", "status", "promote-documentdb"))
    parser.add_argument("--subscription", default=os.getenv("AZURE_SUBSCRIPTION_ID"))
    parser.add_argument("--tenant", default=os.getenv("AZURE_TENANT_ID"))
    parser.add_argument("--resource-group", default=os.getenv("AZURE_RESOURCE_GROUP", "multi-region-demo-rg"))
    parser.add_argument("--primary-region", default=os.getenv("AZURE_PRIMARY_REGION", "eastus"))
    parser.add_argument("--secondary-region", default=os.getenv("AZURE_SECONDARY_REGION", "westus2"))
    parser.add_argument("--cosmos-account", default=os.getenv("COSMOS_ACCOUNT"))
    parser.add_argument("--documentdb-primary", default=os.getenv("DOCUMENTDB_PRIMARY_CLUSTER"))
    parser.add_argument("--documentdb-replica", default=os.getenv("DOCUMENTDB_REPLICA_CLUSTER"))
    parser.add_argument("--documentdb-admin", default=os.getenv("DOCUMENTDB_ADMIN_USER", "demoadmin"))
    parser.add_argument("--client-ip", default=os.getenv("DEMO_CLIENT_IP"))
    parser.add_argument("--principal-id", default=os.getenv("AZURE_PRINCIPAL_ID"))
    parser.add_argument("--service", choices=("all", "cosmos", "documentdb"), default="all")
    return parser


def main() -> None:
    parser = _parser()
    args = parser.parse_args()
    _validate_args(parser, args)
    settings = _settings(args)
    cli = AzureCli(dry_run=args.action == "plan")
    _verify_account(cli, settings)

    if args.action in ("plan", "apply"):
        _ensure_resource_group(cli, settings)
        if args.service in ("all", "cosmos"):
            _provision_cosmos(cli, settings)
        if args.service in ("all", "documentdb"):
            _provision_documentdb(cli, settings)
    elif args.action == "status":
        _show_status(cli, settings, args.service)
    elif args.action == "promote-documentdb":
        _promote_documentdb(cli, settings)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc