"""Oddiy yuklama testi: parallel so'rovlar bilan sayt/API tezligini o'lchaydi.

Faqat o'qish (GET) so'rovlarini yuboradi, shuning uchun ma'lumotlarni
o'zgartirmaydi::

    python scripts/load_test.py --base http://127.0.0.1:8000 --requests 200 --workers 20

Natijada xatolar soni, o'rtacha va p95 javob vaqti ko'rsatiladi.
"""

import argparse
import statistics
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

DEFAULT_PATHS = (
    '/',
    '/api/products/',
    '/api/product-sections/',
    '/api/categories/',
    '/api/banners/',
)


def fetch(base, path):
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(base.rstrip('/') + path, timeout=20) as response:
            response.read()
            status = response.status
    except urllib.error.HTTPError as exc:
        status = exc.code
    except Exception as exc:  # noqa: BLE001 - natija hisobotiga qo'shamiz
        return path, 0, time.perf_counter() - started, str(exc)
    return path, status, time.perf_counter() - started, ''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8000')
    parser.add_argument('--requests', type=int, default=200)
    parser.add_argument('--workers', type=int, default=20)
    parser.add_argument('--paths', nargs='*', default=list(DEFAULT_PATHS))
    args = parser.parse_args()

    paths = args.paths * (args.requests // len(args.paths) + 1)
    paths = paths[: args.requests]

    errors = []
    durations = []
    statuses = {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(fetch, args.base, path) for path in paths]
        for future in as_completed(futures):
            path, status, duration, error = future.result()
            durations.append(duration)
            statuses[status] = statuses.get(status, 0) + 1
            if status != 200:
                errors.append(
                    f'{path}: HTTP {status} {error}'.rstrip()
                )

    durations.sort()
    p95 = durations[min(len(durations) - 1, int(len(durations) * 0.95))]
    print(f"So'rovlar: {len(durations)} (parallel: {args.workers})")
    print(f"Statuslar: {statuses}")
    print(f"O'rtacha: {statistics.mean(durations):.3f}s · p95: {p95:.3f}s")
    if errors:
        print(f"Xatolar: {len(errors)}")
        for line in errors[:10]:
            print(f'  - {line}')
        sys.exit(1)
    print('Barcha so\'rovlar muvaffaqiyatli (0 xato).')


if __name__ == '__main__':
    main()
