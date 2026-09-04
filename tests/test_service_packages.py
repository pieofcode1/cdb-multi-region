import importlib


def test_cosmos_and_documentdb_packages_are_present():
    cosmos_config = importlib.import_module("demos.cosmosdb.config")
    documentdb_config = importlib.import_module("demos.documentdb.config")

    assert hasattr(cosmos_config, "COSMOS_ENDPOINT")
    assert hasattr(documentdb_config, "DocumentDbConfig")
