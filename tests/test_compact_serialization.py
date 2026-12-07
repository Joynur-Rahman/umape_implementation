import pytest

from umape_compact_serialization import UMAPECompactSerializer


@pytest.mark.parametrize(
    "name, lengths",
    [
        ("M1", (33, 32, 32)),
        ("M2", (33, 33, 32, 32)),
        ("M3", (33, 32, 33)),
        ("M4", (33, 33, 32)),
    ],
)
def test_valid_roundtrip(name, lengths):
    fields = UMAPECompactSerializer.SCHEMAS[name]

    message = {
        field: bytes([index + 1]) * length
        for index, (field, length) in enumerate(zip(fields, lengths))
    }
    message["timestamp"] = 12345.678

    payload = UMAPECompactSerializer.pack(name, message)
    decoded = UMAPECompactSerializer.unpack(name, payload)

    for field in fields:
        assert decoded[field] == message[field]

    assert decoded["timestamp"] == pytest.approx(
        message["timestamp"]
    )


@pytest.mark.parametrize(
    "name, field, invalid_value",
    [
        ("M1", "AV1", b"x" * 32),
        ("M2", "AU1", b"x" * 32),
        ("M3", "AR4", b"x" * 32),
        ("M4", "AU4", b"x" * 31),
    ],
)
def test_invalid_field_length_rejected(name, field, invalid_value):
    lengths = UMAPECompactSerializer.FIELD_LENGTHS[name]
    fields = UMAPECompactSerializer.SCHEMAS[name]

    message = {
        key: b"x" * length
        for key, length in zip(fields, lengths)
    }

    message[field] = invalid_value
    message["timestamp"] = 12345.678

    with pytest.raises(ValueError):
        UMAPECompactSerializer.pack(name, message)


def test_non_bytes_field_rejected():
    message = {
        "AV1": "not bytes",
        "AV2": b"x" * 32,
        "AV3": b"x" * 32,
        "timestamp": 12345.678,
    }

    with pytest.raises(TypeError):
        UMAPECompactSerializer.pack("M1", message)


def test_non_numeric_timestamp_rejected():
    message = {
        "AV1": b"x" * 33,
        "AV2": b"x" * 32,
        "AV3": b"x" * 32,
        "timestamp": "invalid",
    }

    with pytest.raises(TypeError):
        UMAPECompactSerializer.pack("M1", message)


def test_truncated_payload_rejected():
    message = {
        "AV1": b"x" * 33,
        "AV2": b"x" * 32,
        "AV3": b"x" * 32,
        "timestamp": 12345.678,
    }

    payload = UMAPECompactSerializer.pack("M1", message)

    with pytest.raises(ValueError):
        UMAPECompactSerializer.unpack("M1", payload[:-1])


def test_unknown_message_rejected():
    with pytest.raises(ValueError):
        UMAPECompactSerializer.pack("M5", {})

    with pytest.raises(ValueError):
        UMAPECompactSerializer.unpack("M5", b"")
