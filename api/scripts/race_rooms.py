"""Три POST одновременно. python scripts/race_rooms.py --base-url http://127.0.0.1:8000

Созданные скриптом мероприятия удаляются после проверки. Демо-данные не меняются.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

import httpx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base-url', default='http://127.0.0.1:8000')
    parser.add_argument('--rounds', type=int, default=3)
    args = parser.parse_args()
    with httpx.Client(base_url=args.base_url, timeout=30) as client:
        clubs_response = client.get('/api/clubs')
        rooms_response = client.get('/api/rooms')
        clubs_response.raise_for_status()
        rooms_response.raise_for_status()
        clubs = clubs_response.json()
        rooms = rooms_response.json()
        if not clubs or not rooms:
            raise RuntimeError('Для гонки нужны хотя бы один клуб и одна аудитория')
        club_id = clubs[0]['id']
        room_id = rooms[0]['id']
        for round_number in range(args.rounds):
            start = datetime.now(timezone.utc) + timedelta(days=30 + round_number)
            payload = dict(title='Гонка за аудиторию', description='Временная проверка BR-1',
                           club_id=club_id, room_id=room_id, capacity=10,
                           starts_at=start.isoformat(), ends_at=(start + timedelta(hours=1)).isoformat())
            barrier = Barrier(3)

            def post(_):
                barrier.wait(timeout=10)
                return client.post('/api/events', json=payload)

            with ThreadPoolExecutor(max_workers=3) as pool:
                responses = list(pool.map(post, range(3)))
            print(f'Раунд {round_number + 1}:', [(r.status_code, r.json().get('detail', 'создано')) for r in responses])
            created = [r.json()['id'] for r in responses if r.status_code == 201]
            try:
                assert len(created) == 1 and sorted(r.status_code for r in responses) == [201, 409, 409]
                print('Повтор после фиксации:', client.post('/api/events', json=payload).json())
            finally:
                for event_id in created:
                    assert client.delete(f'/api/events/{event_id}').status_code == 204


if __name__ == '__main__':
    main()
