import heapq
import math
import random
import sys
import types
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Lightweight stdlib fallbacks when optional third-party packages (networkx/numpy)
# are absent in bare CI/sandbox Python interpreters.
try:
    import networkx  # noqa: F401
except ModuleNotFoundError:
    nx_mod = types.ModuleType("networkx")

    class NetworkXNoPath(Exception):
        pass

    class NodeNotFound(Exception):
        pass

    class Graph:
        def __init__(self):
            self._nodes = {}
            self._adj = {}

        def clear(self):
            self._nodes.clear()
            self._adj.clear()

        def add_node(self, node, **attrs):
            self._nodes[node] = attrs
            self._adj.setdefault(node, {})

        def add_edge(self, u, v, **attrs):
            self.add_node(u)
            self.add_node(v)
            w = attrs.get("weight", 1)
            self._adj[u][v] = w
            self._adj[v][u] = w

    def _dijkstra(graph, source, target, weight="weight"):
        if source not in graph._nodes or target not in graph._nodes:
            raise NodeNotFound(f"{source} or {target} not in graph")
        pq = [(0, source, [source])]
        best = {source: 0}
        while pq:
            cost, u, path = heapq.heappop(pq)
            if u == target:
                return path, cost
            if cost > best.get(u, float("inf")):
                continue
            for v, w in graph._adj.get(u, {}).items():
                nc = cost + w
                if nc < best.get(v, float("inf")):
                    best[v] = nc
                    heapq.heappush(pq, (nc, v, path + [v]))
        raise NetworkXNoPath(f"No path between {source} and {target}")

    nx_mod.Graph = Graph
    nx_mod.NetworkXNoPath = NetworkXNoPath
    nx_mod.NodeNotFound = NodeNotFound
    nx_mod.shortest_path = lambda g, s, t, weight="weight": _dijkstra(g, s, t, weight)[0]
    nx_mod.shortest_path_length = lambda g, s, t, weight="weight": _dijkstra(g, s, t, weight)[1]
    sys.modules["networkx"] = nx_mod

try:
    import numpy  # noqa: F401
except ModuleNotFoundError:
    np_mod = types.ModuleType("numpy")
    np_mod.pi = math.pi
    np_mod.sin = math.sin

    def _std(values):
        vals = list(values)
        if not vals:
            return 0.0
        mean = sum(vals) / len(vals)
        return math.sqrt(sum((x - mean) ** 2 for x in vals) / len(vals))

    class _RandomState:
        def __init__(self, seed=None):
            self._rng = random.Random(seed)

        def normal(self, loc=0.0, scale=1.0):
            return self._rng.gauss(loc, scale)

    np_mod.std = _std
    np_mod.random = types.SimpleNamespace(RandomState=_RandomState)
    sys.modules["numpy"] = np_mod

from models import ParkFactory, AttractionStatus  # noqa: E402
from data import DataGenerator  # noqa: E402
from agents import MonitorAgent, PlannerAgent, SchedulerAgent, EmergencyAgent  # noqa: E402
from engine import PredictorEngine, OptimizerEngine  # noqa: E402


class ThemeParkAgentTests(unittest.TestCase):
    def test_park_factory_builds_connected_topology_and_routes(self):
        disney = ParkFactory.create_park("disneyland")
        universal = ParkFactory.create_park("universal")

        self.assertGreaterEqual(len(disney.zones), 6)
        self.assertGreaterEqual(len(disney.attractions), 8)
        self.assertGreaterEqual(len(universal.zones), 5)

        path, dist = disney.get_shortest_path("mickey_avenue", "adventure")
        self.assertTrue(len(path) >= 2)
        self.assertEqual(path[0], "mickey_avenue")
        self.assertEqual(path[-1], "adventure")
        self.assertLess(dist, 30)

        route = disney.get_optimal_route(["飞跃地平线", "创极速光轮"], "mickey_avenue")
        self.assertEqual(route[0], "mickey_avenue")
        self.assertEqual(set(route[1:]), {"飞跃地平线", "创极速光轮"})

    def test_monitor_agent_triggers_extreme_wait_and_capacity_alerts(self):
        park = ParkFactory.create_park("disneyland")
        park.current_visitors = int(park.max_capacity * 0.96)
        for idx, att in enumerate(park.attractions.values()):
            if idx < 4:
                att.update_wait_time(135)
                att.queue_length = 800

        monitor = MonitorAgent(park)
        recs = monitor.run()
        rec_types = {r.recommendation_type for r in recs}
        self.assertIn("high_wait_system", rec_types)
        self.assertIn("extreme_wait", rec_types)
        self.assertIn("park_capacity", rec_types)
        self.assertGreaterEqual(len(monitor.get_current_alerts()), 2)

    def test_simulation_predictor_optimizer_and_all_agents_run(self):
        park = ParkFactory.create_park("disneyland")
        gen = DataGenerator(park, seed=42)
        sim_time = datetime(2026, 6, 1, 13, 0)
        for _ in range(4):
            gen.update_park_state(sim_time)

        self.assertGreater(park.current_visitors, 0)
        summary = park.get_attraction_status_summary()
        self.assertEqual(summary["total"], len(park.attractions))

        predictor = PredictorEngine(park)
        pred = predictor.predict_wait_time("飞跃地平线", minutes_ahead=30)
        self.assertNotIn("error", pred)
        self.assertGreaterEqual(pred["predicted_wait"], 5)

        optimizer = OptimizerEngine(park)
        opt_summary = optimizer.get_optimization_summary()
        self.assertIn("capacity_analysis", opt_summary)
        self.assertIn("staff_allocation", opt_summary)

        for agent_cls in (PlannerAgent, SchedulerAgent, EmergencyAgent):
            agent = agent_cls(park)
            result = agent.run()
            self.assertIsInstance(result, list)
            self.assertEqual(agent.get_status()["enabled"], True)


if __name__ == "__main__":
    unittest.main()
