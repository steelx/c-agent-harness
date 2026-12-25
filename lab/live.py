"""Select a local oMLX model and start the learner's program in the lab."""
import getpass
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import subprocess
import sys

HOST = "127.0.0.1"
PORT = 8000
LAB = Path(__file__).resolve().parent
QUESTION = ("Use read_file to inspect demo.c. Which port does the function return? "
            "Include the file and function names.")


def models(key):
    client = HTTPConnection(HOST, PORT, timeout=5)
    try:
        headers = {"Authorization": "Bearer " + key} if key else {}
        client.request("GET", "/v1/models", headers=headers)
        response = client.getresponse()
        if response.status == 401:
            raise ValueError("oMLX rejected the key. Check your local server settings.")
        if response.status != 200:
            raise ValueError(f"GET /v1/models returned HTTP {response.status}")
        payload = json.loads(response.read())
        return [row["id"] for row in payload["data"] if isinstance(row["id"], str)]
    finally:
        client.close()


def main():
    exe = LAB.parent / "build" / "debug" / "harness"
    if not exe.is_file():
        raise ValueError("Build the debug target first.")
    if not sys.stdin.isatty():
        raise ValueError("Run this launcher in an interactive terminal.")
    key = getpass.getpass("Local oMLX API key (hidden): ").strip()
    if not key:
        raise ValueError("Enter the key configured in oMLX.")
    ids = models(key)
    if not ids:
        raise ValueError("No local models found. Check oMLX settings.")
    for index, model in enumerate(ids, 1):
        print(index, model)
    choice = int(input("Number of a local model with tool support: "))
    if not 1 <= choice <= len(ids):
        raise ValueError("Select one of the listed numbers.")
    env = dict(os.environ, OMLX_API_KEY=key, OMLX_MODEL=ids[choice - 1],
               OMLX_URL=f"http://{HOST}:{PORT}/v1/chat/completions",
               NO_PROXY=HOST, no_proxy=HOST)
    return subprocess.run([exe, QUESTION], cwd=LAB, env=env).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, HTTPException, ValueError, KeyError, TypeError, EOFError) as exc:
        sys.exit(f"Cannot start the live lab. {exc}")
    except KeyboardInterrupt:
        sys.exit("Cancelled.")
