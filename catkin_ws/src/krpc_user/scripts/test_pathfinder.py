import argparse
import math
import random
import time
from typing import List

from models import KRPCCheckpoint
from pathfinder import checkpoint_distance, find_fastest_path_brute, path_lenth


def make_cp(cp_id: int, x: float, y: float, z: float) -> KRPCCheckpoint:
    return KRPCCheckpoint(
        checkpoint_id=cp_id,
        position=(x, y, z),
        marker_pose=None,
        score_bands=[],
        attitude=None,
    )


def generate_points(count: int, seed: int = 42) -> List[KRPCCheckpoint]:
    rng = random.Random(seed)
    return [
        make_cp(
            i,
            round(rng.uniform(0.0, 10.0), 2),
            round(rng.uniform(0.0, 10.0), 2),
            round(rng.uniform(0.0, 10.0), 2),
        )
        for i in range(1, count + 1)
    ]


def print_path_details(
    label: str,
    start: KRPCCheckpoint,
    order: List[KRPCCheckpoint],
    end: KRPCCheckpoint,
) -> None:
    full_path = [start, *order, end]
    total = path_lenth(start, order, end)

    print(f"=== {label} ===")
    print("Order: " + " -> ".join(str(cp.checkpoint_id) for cp in full_path))
    for i in range(len(full_path) - 1):
        a = full_path[i]
        b = full_path[i + 1]
        d = checkpoint_distance(a.position, b.position)
        print(
            f"  CP {a.checkpoint_id} {a.position} -> "
            f"CP {b.checkpoint_id} {b.position} : {d:.4f}"
        )
    print(f"Total length: {total:.4f}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark brute-force pathfinder")
    parser.add_argument(
        "--cp",
        type=int,
        default=8,
        help="Number of checkpoints to generate and test (default: 8)",
    )
    args = parser.parse_args()

    if args.cp < 1:
        parser.error("--cp must be at least 1")

    start = make_cp(0, 0.0, 0.0, 0.0)
    end = make_cp(args.cp + 1, 10.0, 10.0, 10.0)
    points = generate_points(args.cp)

    print_path_details("Original (unsorted) order", start, points, end)

    total_perms = math.factorial(args.cp)
    t0 = time.perf_counter()
    best = find_fastest_path_brute(start, points, end)
    elapsed = time.perf_counter() - t0

    print_path_details("Optimal (brute-force) order", start, best, end)
    print(
        f"Checked {total_perms:,} permutations ({args.cp} checkpoints) in {elapsed:.4f} s"
    )
