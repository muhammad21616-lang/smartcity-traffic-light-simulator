
"""SmartCity AI - Traffic simulation engine.
Synthetic traffic data with rule-based adaptive signal control.
No machine-learning model is trained.
"""

import csv
import random
from collections import deque
from dataclasses import dataclass


DIRECTIONS = ("N", "S", "E", "W")
AXIS = {
    "N": "NS",
    "S": "NS",
    "E": "EW",
    "W": "EW",
}


@dataclass
class Vehicle:
    lane: str
    arrival: float
    color: tuple = (255, 190, 70)
    progress: float = 0.0


class Simulation:
    def __init__(self, seed=42, demand=1.0, mode="Adaptive"):
        self.seed = seed
        self.demand = demand
        self.mode = mode
        self.rng = random.Random(seed)

        self.time = 0.0
        self.phase = "NS"
        self.phase_elapsed = 0.0
        self.yellow = False
        self.yellow_elapsed = 0.0

        self.queues = {d: deque() for d in DIRECTIONS}
        self.moving = []

        self.arrival_rate = {
            "N": 0.19,
            "S": 0.19,
            "E": 0.13,
            "W": 0.13,
        }

        self.completed = 0
        self.spawned = 0
        self.wait_total = 0.0
        self.max_wait = 0.0
        self.wait_samples = []
        self.queue_samples = []
        self.throughput_samples = []
        self.departures = []
        self.switches = 0
        self.last_discharge = 0.0
        self.sample_timer = 0.0

    def rate(self, lane):
        return self.demand * self.arrival_rate[lane]

    @property
    def total_queue(self):
        return sum(len(q) for q in self.queues.values())

    @property
    def movement_queue(self):
        return {
            d: len(self.queues[d]) for d in DIRECTIONS
        }

    @property
    def avg_wait(self):
        if not self.wait_samples:
            return 0.0
        return sum(self.wait_samples) / len(self.wait_samples)

    @property
    def throughput(self):
        return self.completed

    def switch_phase(self):
        self.phase = "EW" if self.phase == "NS" else "NS"
        self.phase_elapsed = 0.0
        self.yellow = False
        self.yellow_elapsed = 0.0
        self.switches += 1

    def step(self, dt=0.1):
        if dt <= 0:
            return

        self.time += dt
        self.phase_elapsed += dt

        # Generate synthetic vehicle arrivals.
        for lane in DIRECTIONS:
            probability = 1 - pow(
                2.718281828, -self.rate(lane) * dt
            )

            if self.rng.random() < probability:
                vehicle = Vehicle(
                    lane=lane,
                    arrival=self.time,
                    color=(
                        self.rng.randint(80, 255),
                        self.rng.randint(100, 220),
                        self.rng.randint(80, 255),
                    ),
                )
                self.queues[lane].append(vehicle)
                self.spawned += 1

        # Signal control.
        if self.mode == "Fixed-time":
            if self.phase_elapsed >= 16:
                self.switch_phase()

        else:
            current_queue = sum(
                len(self.queues[d])
                for d in DIRECTIONS
                if AXIS[d] == self.phase
            )
            other_axis = "EW" if self.phase == "NS" else "NS"
            other_queue = sum(
                len(self.queues[d])
                for d in DIRECTIONS
                if AXIS[d] == other_axis
            )

            if self.phase_elapsed >= 7:
                if self.phase_elapsed >= 28:
                    self.switch_phase()
                elif other_queue > current_queue * 1.25 + 2:
                    self.switch_phase()

        # Release vehicles when their direction has a green signal.
        if not self.yellow:
            self.last_discharge += dt

            if self.last_discharge >= 1.9:
                self.last_discharge = 0.0

                for lane in DIRECTIONS:
                    if AXIS[lane] == self.phase and self.queues[lane]:
                        vehicle = self.queues[lane].popleft()
                        wait = max(0, self.time - vehicle.arrival)

                        self.wait_total += wait
                        self.max_wait = max(self.max_wait, wait)
                        self.wait_samples.append(wait)
                        self.departures.append({
                            "time": self.time,
                            "lane": lane,
                            "wait": wait,
                        })

                        vehicle.progress = 0.0
                        self.moving.append(vehicle)
                        self.completed += 1

                        break

        # Move vehicles through the intersection.
        for vehicle in self.moving[:]:
            vehicle.progress += dt * 0.65

            if vehicle.progress >= 1:
                self.moving.remove(vehicle)

        # Record performance data.
        self.sample_timer += dt

        if self.sample_timer >= 2:
            self.sample_timer = 0.0

            self.queue_samples.append({
                "time": self.time,
                **{
                    d: len(self.queues[d])
                    for d in DIRECTIONS
                },
                "total": self.total_queue,
            })

            self.throughput_samples.append({
                "time": self.time,
                "completed": self.completed,
            })


def compare(seed=42, demand=1.0, horizon=240):
    """Compare fixed-time and adaptive strategies."""

    results = {}

    for mode in ("Fixed-time", "Adaptive"):
        sim = Simulation(
            seed=seed,
            demand=demand,
            mode=mode,
        )

        while sim.time < horizon:
            sim.step(0.1)

        results[mode] = {
            "completed": sim.completed,
            "average_wait": sim.avg_wait,
            "max_wait": sim.max_wait,
            "remaining_queue": sim.total_queue,
            "spawned": sim.spawned,
            "queue_history": sim.queue_samples,
        }

    return results


def export_csv(simulation, filename="traffic_results.csv"):
    """Export recorded traffic performance data."""

    with open(filename, "w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Time",
            "Direction",
            "Waiting Time",
        ])

        for row in simulation.departures:
            writer.writerow([
                round(row["time"], 2),
                row["lane"],
                round(row["wait"], 2),
            ])

