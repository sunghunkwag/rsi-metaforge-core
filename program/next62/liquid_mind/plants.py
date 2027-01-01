"""Plants whose valves are turned by hand: chemistry that really runs, in the simulator Cantera (BSD licence), which engineers use for engines, burners and reactors.

A tank, three pipes that lead into it, each with a gas of its own behind a valve, one that leads out of it, and a jacket around it that heats or cools. What burns, how hot the gases come in, how large the tank is and how fast time runs
in it is another matter in every one of them. The instruments show the temperature, the pressure, the flows, the valves, and how much there is of every substance. Nothing is to be gained here.
"""
from __future__ import annotations

import importlib.util

import numpy as np

KINDS = {"hydrogen": ("h2o2", ["H2:1", "H2:2, AR:1"], ["O2:1", "O2:1, AR:4"], ["AR:1", "H2O:1"]),      # what is known of its chemistry, and what may come through each of the pipes
         "gas": ("gri30", ["CH4:1", "CH4:9, C2H6:1", "C3H8:1", "H2:1, CO:1", "CH4:3, H2:1", "CH3OH:1"], ["O2:0.21, N2:0.79", "O2:1", "O2:1, CO2:3"], ["N2:1", "H2O:1", "CO2:1", "AR:1"]),
         "ammonia": ("example_data/ammonia-CO-H2-Alzueta-2023", ["NH3:1", "NH3:4, H2:1", "NH3:1, CO:1"], ["O2:0.21, N2:0.79", "O2:1"], ["N2:1", "H2O:1", "AR:1"])}
BURST = 4e6                             # above this pressure a safety valve opens


def plants() -> dict:
    return {"reactor": [f"plant/{k}" for k in KINDS]} if importlib.util.find_spec("cantera") else {}


class Tank:
    """One of them. The valves stand where they were turned to; every move turns them a little further."""

    def __init__(self, kind: str, seed: int, ct):
        self.ct, self.dice = ct, np.random.default_rng(seed)
        known, *self.feeds = KINDS[kind]
        self.gas = ct.Solution(f"{known}.yaml")
        self.begin()

    def begin(self):
        ct, d, gas = self.ct, self.dice, self.gas
        span, volume = np.exp(d.uniform(np.log(2e-4), np.log(2.), 1))[0], np.exp(d.uniform(np.log(1e-5), np.log(1e-1)))     # seconds that a tick lasts; cubic metres
        self.tick, air, pressure = span / 20, ct.Reservoir(ct.Solution("air.yaml")), ct.one_atm * np.exp(d.uniform(0, 2))
        behind = []
        for mixtures in self.feeds:
            gas.TPX = d.uniform(300, 1100), 3 * BURST, mixtures[d.integers(len(mixtures))]
            behind.append(ct.Reservoir(gas))
        gas.TPX = d.uniform(300, 1500), pressure, self.feeds[2][0]
        self.tank = ct.IdealGasReactor(gas, volume=volume)
        full = self.tank.mass / span                                                           # all valves open, the tank is filled anew in some twenty ticks
        self.most = full * np.exp(d.uniform(-1.5, .5, 3))
        self.inlets = [ct.MassFlowController(a, self.tank, mdot=0.) for a in behind]
        self.outlet, self.wide = ct.Valve(self.tank, air, K=0.), 3 * full / ct.one_atm
        self.safe = ct.Valve(self.tank, air, K=lambda over: 100 * self.wide * max(over - BURST, 0.))
        self.jacket = ct.Reservoir(ct.Solution("air.yaml"))
        self.wall = ct.Wall(self.jacket, self.tank, A=1., U=full * 1500 * np.exp(d.uniform(-4, 1)))
        self.net = ct.ReactorNet([self.tank])
        self.knob, self.turn = d.uniform(0, 1, 5), d.uniform(.05, .5, 5)
        self.set()
        self.net.initialize()

    def set(self):
        for inlet, most, x in zip(self.inlets, self.most, self.knob):
            inlet.mass_flow_rate = most * x ** 2
        self.outlet.valve_coeff = self.wide * self.knob[3] ** 2
        self.jacket.phase.TP = 300 + 1700 * self.knob[4], self.ct.one_atm
        self.jacket.syncState()

    def step(self, move: np.ndarray) -> bool:
        """One tick; true if this one broke down and another stands in its place."""
        self.knob = np.clip(self.knob + self.turn * np.nan_to_num(move), 0, 1)
        self.set()
        try:
            self.net.reinitialize()
            self.net.advance(self.net.time + self.tick)
        except self.ct.CanteraError:
            self.begin()
            return True
        return False

    def told(self) -> np.ndarray:
        gas = self.tank.phase
        return np.concatenate([[gas.T, np.log10(gas.P), gas.density, gas.heat_release_rate, self.outlet.mass_flow_rate / self.wide], [f.mass_flow_rate for f in self.inlets] / self.most, self.knob, np.log10(np.maximum(gas.X, 1e-9))])


class Plant:
    players, turns, buttons, joints = 1, False, 0, 5

    def __init__(self, name: str, seeds: list, dice: np.random.Generator):
        import cantera
        self.tanks = [Tank(name.partition("/")[2], s, cantera) for s in seeds]

    def sight(self):
        return {"instruments": np.stack([t.told() for t in self.tanks]).astype(np.float32)}

    def start(self):
        z = np.zeros(len(self.tanks), np.float32)
        return self.sight(), z, z.copy(), z.astype(bool), z.astype(bool), None

    def step(self, moves: np.ndarray):
        z = np.zeros(len(self.tanks), np.float32)
        ended = np.array([t.step(m) for t, m in zip(self.tanks, moves)])
        return self.sight(), z, z.copy(), ended, z.astype(bool), None

    def close(self):
        self.tanks = []
