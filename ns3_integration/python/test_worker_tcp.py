import socket
import json

HOST = "127.0.0.1"
PORT = 8765


def request(sock, operation, payload=None):
    data = {"operation": operation}

    if payload is not None:
        data["payload"] = payload

    sock.sendall((json.dumps(data) + "\n").encode())

    response = b""

    while not response.endswith(b"\n"):
        chunk = sock.recv(4096)

        if not chunk:
            raise ConnectionError("Worker disconnected")

        response += chunk

    result = json.loads(response.decode())

    if not result.get("ok"):
        raise RuntimeError(result.get("error"))

    return result


with socket.create_connection((HOST, PORT), timeout=10) as sock:
    print("TCP connection established.")

    result = request(sock, "START")
    print("M1 generated:", result["size"], "bytes")

    for operation, expected in [
        ("RECEIVE_M1", "M2"),
        ("RECEIVE_M2", "M3"),
        ("RECEIVE_M3", "M4"),
    ]:
        result = request(sock, operation, result["payload"])

        assert result["message"] == expected

        print(expected, "generated:", result["size"], "bytes")

    result = request(
        sock,
        "RECEIVE_M4",
        result["payload"]
    )

    assert result["authentication"] == "SUCCESS"
    assert result["session_key_match"] is True

    print("Final authentication:", result["authentication"])
    print("Session key agreement:", result["session_key_match"])

print("TCP WORKER TEST PASSED")
