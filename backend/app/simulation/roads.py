"""Weighted street intersections, derived from the Phase 1 block dimensions."""
from collections import defaultdict
from heapq import heappop, heappush

from app.simulation.city import Household

Node = tuple[int, int]


class Roads:
    def __init__(self, homes: tuple[Household, ...]):
        self.edges: dict[Node, dict[Node, int]] = defaultdict(dict)
        self.frontage: dict[str, Node] = {}
        for home in homes:
            x, z = 18 * round(home.x / 18), 16 * round(home.z / 16)
            corners = [(x-9,z-8), (x+9,z-8), (x+9,z+8), (x-9,z+8)]
            for a, b in zip(corners, corners[1:] + corners[:1]):
                length = abs(a[0]-b[0]) + abs(a[1]-b[1])
                self.edges[a][b] = self.edges[b][a] = length
            self.frontage[home.id] = (x + (9 if home.x > x else -9),
                                      z + (8 if home.z > z else -8))

    def shortest(self, start: Node, end: Node):
        queue = [(0, start)]
        costs = {start: 0}
        previous = {}
        while queue:
            cost, node = heappop(queue)
            if node == end:
                path = [node]
                while node != start:
                    node = previous[node]
                    path.append(node)
                return cost, tuple(reversed(path))
            if cost != costs[node]:
                continue
            for neighbor, length in self.edges[node].items():
                distance = cost + length
                if distance < costs.get(neighbor, float("inf")):
                    costs[neighbor] = distance
                    previous[neighbor] = node
                    heappush(queue, (distance, neighbor))
        raise ValueError("No connected road route")
