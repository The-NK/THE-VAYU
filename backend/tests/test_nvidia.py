from cryptography.fernet import Fernet

from vayu_engine.providers import nvidia
from vayu_engine.providers.vault import OwnerCredentialVault


def test_numeric_discovery_and_persistent_revocation(tmp_path):
    cipher = Fernet(Fernet.generate_key())
    path = tmp_path / "vault.enc"
    env = {
        "NVIDIA_API_KEY" + suffix: "synthetic-value-" + value
        for suffix, value in [("_10", "ten"), ("_2", "two"), ("", "base"), ("_11", "two")]
    }
    vault = OwnerCredentialVault(path, cipher)
    assert vault.discover_env_credentials(env)["duplicates"] == 1
    items = vault.list_metadata(actor_role="owner")["items"]
    assert [i["label"] for i in items] == ["nvidia env base", "nvidia env #2", "nvidia env #10"]
    assert "synthetic-value" not in str(items)
    assert b"synthetic-value" not in path.read_bytes()
    vault.set_status(items[0]["credential_id"], actor_role="owner", status="revoked")
    vault.delete_credential(items[1]["credential_id"], actor_role="owner")
    restored = OwnerCredentialVault(path, cipher)
    assert restored.discover_env_credentials(env)["discovered"] == 0
    assert restored.get_enabled_secret("nvidia") == env["NVIDIA_API_KEY_10"]


def test_discovery_does_not_infer_capabilities(tmp_path, monkeypatch):
    vault = OwnerCredentialVault(tmp_path / "vault", Fernet(Fernet.generate_key()))
    assert nvidia.inventory(vault)["status"] == "unconfigured"
    vault.discover_env_credentials({"NVIDIA_API_KEY": "synthetic-value-demo"})

    class Connection:
        status = 200

        def __init__(self, host, timeout):
            assert host == "integrate.api.nvidia.com"

        def request(self, method, path, headers):
            assert (method, path) == ("GET", "/v1/models")

        def getresponse(self):
            return self

        def read(self, n):
            return b'{"data":[{"id":"fixture/model"}]}'

        def close(self):
            pass

    monkeypatch.setattr(nvidia, "HTTPSConnection", Connection)
    result = nvidia.inventory(vault)
    assert result["models"][0]["available"] is False
    expected = {
        302: "http_302",
        401: "invalid_credentials",
        403: "entitlement_denied",
        429: "rate_limited",
        503: "service_unavailable",
    }
    for code, status in expected.items():
        Connection.status = code
        result = nvidia.inventory(vault)
        assert result["status"] == status
        assert result["models"] == []
        assert result["inference"] == "not_run"
