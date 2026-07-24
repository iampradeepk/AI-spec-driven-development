import argparse
import json
import math
import time
import urllib.request


def latency_ms(url: str) -> float:
    started = time.perf_counter()
    with urllib.request.urlopen(url, timeout=10) as response:  # noqa: S310
        if response.status != 200:
            raise RuntimeError(f"{url} returned HTTP {response.status}")
        response.read()
    return (time.perf_counter() - started) * 1000


def percentile(values: list[float], percentile_value: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(percentile_value * len(ordered)) - 1)
    return ordered[index]


def measure(url: str, requests: int) -> dict[str, float]:
    latency_ms(url)
    samples = [latency_ms(url) for _ in range(requests)]
    return {
        "minimum_ms": round(min(samples), 2),
        "median_ms": round(percentile(samples, 0.50), 2),
        "p95_ms": round(percentile(samples, 0.95), 2),
        "maximum_ms": round(max(samples), 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark the local non-LLM MVP surfaces")
    parser.add_argument("--api-base", default="http://host.docker.internal:8000")
    parser.add_argument("--web-base", default="http://host.docker.internal:3000")
    parser.add_argument("--requests", type=int, default=30)
    args = parser.parse_args()

    results = {
        "api_projects": measure(f"{args.api_base}/api/v1/projects", args.requests),
        "web_projects": measure(f"{args.web_base}/projects", args.requests),
    }
    print(json.dumps(results, indent=2))
    if results["api_projects"]["p95_ms"] >= 500:
        raise SystemExit("API p95 exceeded 500 ms")
    if results["web_projects"]["p95_ms"] >= 2000:
        raise SystemExit("Web dashboard p95 exceeded 2000 ms")


if __name__ == "__main__":
    main()
