import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from uuid import uuid4

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description="Проверка трёх одновременных запросов к одной аудитории")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    run_id = uuid4()
    starts = datetime(2042, 1, 1, tzinfo=timezone.utc) + timedelta(hours=run_id.int % 100_000)
    barrier = Barrier(3, timeout=10)

    def create(index: int) -> httpx.Response:
        payload = {
            "title": f"Проверка аудитории {run_id.hex[:8]} / {index}",
            "club_id": 1,
            "room_id": 1,
            "capacity": 10,
            "starts_at": starts.isoformat(),
            "ends_at": (starts + timedelta(minutes=45)).isoformat(),
        }
        with httpx.Client(base_url=args.url, timeout=10) as client:
            barrier.wait()
            return client.post("/api/events", json=payload)

    with ThreadPoolExecutor(max_workers=3) as executor:
        replies = list(executor.map(create, range(1, 4)))

    for index, result in enumerate(replies, 1):
        body = result.json()
        print(f"{index}: {result.status_code} {body.get('detail') or body.get('title')}")
    if sorted(result.status_code for result in replies) != [201, 409, 409]:
        raise SystemExit("Ожидались один ответ 201 и два ответа 409")


if __name__ == "__main__":
    main()
