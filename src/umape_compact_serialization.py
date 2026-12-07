import struct


class UMAPECompactSerializer:
    """
    Compact binary serialization for UMAPE M1-M4.

    Format:
    - Raw cryptographic fields in fixed order
    - Timestamp encoded as an 8-byte network-order double
    """

    SCHEMAS = {
        "M1": ("AV1", "AV2", "AV3"),
        "M2": ("AV1", "AU1", "AU2", "AU3"),
        "M3": ("AR1", "AR3", "AR4"),
        "M4": ("AR1", "AU1", "AU4"),
    }

    FIELD_LENGTHS = {
        "M1": (33, 32, 32),
        "M2": (33, 33, 32, 32),
        "M3": (33, 32, 33),
        "M4": (33, 33, 32),
    }

    TIMESTAMP_LENGTH = 8

    @classmethod
    def pack(cls, message_name, message):

        if message_name not in cls.SCHEMAS:
            raise ValueError(f"Unknown message: {message_name}")

        output = bytearray()

        fields = cls.SCHEMAS[message_name]
        lengths = cls.FIELD_LENGTHS[message_name]

        for field, expected_length in zip(fields, lengths):

            value = message.get(field)

            if not isinstance(value, bytes):
                raise TypeError(f"{field} must be bytes")

            if len(value) != expected_length:
                raise ValueError(
                    f"{field}: expected {expected_length} bytes, "
                    f"received {len(value)}"
                )

            output.extend(value)

        timestamp = message.get("timestamp")

        if not isinstance(timestamp, (int, float)):
            raise TypeError("timestamp must be numeric")

        output.extend(struct.pack("!d", float(timestamp)))

        return bytes(output)

    @classmethod
    def unpack(cls, message_name, payload):

        if message_name not in cls.SCHEMAS:
            raise ValueError(f"Unknown message: {message_name}")

        fields = cls.SCHEMAS[message_name]
        lengths = cls.FIELD_LENGTHS[message_name]

        expected_size = (
            sum(lengths) + cls.TIMESTAMP_LENGTH
        )

        if len(payload) != expected_size:
            raise ValueError(
                f"{message_name}: expected {expected_size} bytes, "
                f"received {len(payload)}"
            )

        result = {}
        offset = 0

        for field, length in zip(fields, lengths):

            result[field] = payload[offset:offset + length]
            offset += length

        result["timestamp"] = struct.unpack(
            "!d",
            payload[offset:offset + cls.TIMESTAMP_LENGTH]
        )[0]

        return result
