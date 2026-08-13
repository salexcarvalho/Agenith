from agenith.storage.port import StoragePort


class FakeStorage:
    def __init__(self, reachable: bool) -> None:
        self._reachable = reachable

    def ping(self) -> bool:
        return self._reachable


def test_storage_port_contract_reachable() -> None:
    storage: StoragePort = FakeStorage(reachable=True)
    assert storage.ping() is True


def test_storage_port_contract_unreachable() -> None:
    storage: StoragePort = FakeStorage(reachable=False)
    assert storage.ping() is False
