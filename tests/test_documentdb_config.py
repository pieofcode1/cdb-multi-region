from demos.documentdb.config import DocumentDbConfig, load_documentdb_config


def test_uri_encodes_credentials():
    config = DocumentDbConfig(
        primary_cluster="primary",
        replica_cluster="replica",
        username="demo@example.com",
        password="p@ss/word",
    )

    assert "demo%40example.com:p%40ss%2Fword" in config.primary_uri
    assert "@primary.mongocluster.cosmos.azure.com/" in config.primary_uri
    assert "@primary.global.mongocluster.cosmos.azure.com/" in config.global_uri


def test_loader_reports_all_missing_settings(monkeypatch):
    names = (
        "DOCUMENTDB_PRIMARY_CLUSTER",
        "DOCUMENTDB_REPLICA_CLUSTER",
        "DOCUMENTDB_ADMIN_USER",
        "DOCUMENTDB_ADMIN_PASSWORD",
    )
    for name in names:
        monkeypatch.delenv(name, raising=False)

    try:
        load_documentdb_config()
    except ValueError as exc:
        for name in names:
            assert name in str(exc)
    else:
        raise AssertionError("Expected missing DocumentDB settings to fail")