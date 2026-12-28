from itertools import permutations
from math import sqrt
from typing import List

from models import KRPCCheckpoint, Position
from utils import pairwise


def checkpoint_distance(pos1: Position, pos2: Position) -> float:
    dx = pos2[0] - pos1[0]
    dy = pos2[1] - pos1[1]
    dz = pos2[2] - pos1[2]

    return sqrt(dx**2 + dy**2 + dz**2)


def path_lenth(
    start: KRPCCheckpoint, points: List[KRPCCheckpoint], end: KRPCCheckpoint
) -> float:
    path: List[KRPCCheckpoint] = [start, *points, end]
    return sum(checkpoint_distance(a.position, b.position) for a, b in pairwise(path))


def find_fastest_path_brute(
    start: KRPCCheckpoint, points: List[KRPCCheckpoint], end: KRPCCheckpoint
) -> List[KRPCCheckpoint]:
    best_permutation: List[KRPCCheckpoint] = []
    best_permutation_len: float = float("inf")

    for checkpoint_order in permutations(points):
        current_order = list(checkpoint_order)
        current_path_length: float = path_lenth(start, current_order, end)

        if current_path_length < best_permutation_len:
            best_permutation = current_order
            best_permutation_len = current_path_length

    return best_permutation
