from concurrent.futures import ThreadPoolExecutor

import pytest
from cryptography.fernet import Fernet, InvalidToken

from vayu_engine.tools.notes_store import NotesAndConversationsStore


def test_notes_restart_and_isolation(tmp_path):
    path = tmp_path / "notes.enc"
    key = Fernet(Fernet.generate_key())
    store = NotesAndConversationsStore(path, key)
    note = store.create_note(account_id="tester", title="private blue lake", content="synthetic")
    topic = store.create_conversation(account_id="tester", title="restricted topic")
    store.update_conversation(topic["conversation_id"], account_id="tester", pinned=True)
    raw = path.read_bytes()
    assert b"private blue lake" not in raw and b"restricted topic" not in raw
    with pytest.raises(InvalidToken):
        NotesAndConversationsStore(path, Fernet(Fernet.generate_key()))
    assert path.read_bytes() == raw
    store = NotesAndConversationsStore(path, key)
    assert store.list_notes(account_id="tester") == [note]
    assert store.list_conversations(account_id="tester")[0]["pinned"]
    assert not store.list_notes(account_id="owner")
    assert not store.list_conversations(account_id="owner")
    with pytest.raises(KeyError, match="note_not_found"):
        store.update_note(note["note_id"], account_id="owner", title="forbidden")
    assert store.list_notes(account_id="tester")[0]["title"] == "private blue lake"
    with pytest.raises(KeyError, match="conversation_not_found"):
        store.update_conversation(topic["conversation_id"], account_id="owner", title="stolen")
    assert store.list_conversations(account_id="tester")[0]["title"] == "restricted topic"
    store.delete_note(note["note_id"], account_id="tester")
    assert NotesAndConversationsStore(path, key).list_notes(account_id="tester") == []


def test_notes_failed_write(tmp_path, monkeypatch):
    path = tmp_path / "notes.enc"
    key = Fernet(Fernet.generate_key())
    store = NotesAndConversationsStore(path, key)
    note = store.create_note(account_id="a", title="old", content="old")

    def fail(*args):
        raise OSError("disk unavailable")

    monkeypatch.setattr(type(path), "replace", fail)
    with pytest.raises(OSError):
        store.update_note(note["note_id"], account_id="a", title="lost")
    assert store.list_notes(account_id="a") == [note]
    assert NotesAndConversationsStore(path, key).list_notes(account_id="a") == [note]
    assert list(tmp_path.iterdir()) == [path]


def test_concurrent_notes(tmp_path):
    path = tmp_path / "notes.enc"
    key = Fernet(Fernet.generate_key())
    store = NotesAndConversationsStore(path, key)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(
            pool.map(
                lambda i: store.create_note(account_id="a", title=str(i), content=""), range(20)
            )
        )
    assert len(NotesAndConversationsStore(path, key).list_notes(account_id="a")) == 20
