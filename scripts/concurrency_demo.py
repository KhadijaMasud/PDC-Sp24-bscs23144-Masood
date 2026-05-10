import threading
from typing import Any

import httpx

BASE_URL = "http://127.0.0.1:8000"


def run_update(name: str, doc_id: int, version: int, content: str, results: dict[str, Any]) -> None:
    payload = {"content": content, "version": version}
    response = httpx.put(f"{BASE_URL}/documents/{doc_id}", json=payload, timeout=10)
    results[name] = {
        "status": response.status_code,
        "body": response.json(),
        "headers": dict(response.headers),
    }


def main() -> None:
    create_payload = {"title": "Concurrency Demo", "content": "v1"}
    created = httpx.post(f"{BASE_URL}/documents", json=create_payload, timeout=10)
    created.raise_for_status()
    doc = created.json()

    doc_id = doc["id"]
    version = doc["version"]

    results: dict[str, Any] = {}

    t1 = threading.Thread(
        target=run_update,
        args=("user_a", doc_id, version, "edit from user A", results),
    )
    t2 = threading.Thread(
        target=run_update,
        args=("user_b", doc_id, version, "edit from user B", results),
    )

    t1.start()
    t2.start()
    t1.join()
    t2.join()

    final = httpx.get(f"{BASE_URL}/documents/{doc_id}", timeout=10).json()

    print("Concurrent update results:")
    for name, data in results.items():
        print(f"- {name}: {data['status']} -> {data['body']}")
        print(f"  X-Student-ID header: {data['headers'].get('x-student-id')}")

    print("Final document state:")
    print(final)


if __name__ == "__main__":
    main()
