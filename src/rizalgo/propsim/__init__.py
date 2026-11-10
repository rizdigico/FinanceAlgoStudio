"""PropSim: prop-firm evaluation simulator.

    spec        programme schema (pydantic) and the YAML loader for configs/propfirms
    engine      numba rule engine for one account path (run_days for hand-built sequences)
    policy      position-size policy
    montecarlo  block-bootstrap Monte Carlo, edge scenarios, PropSimResult
    sizing      policy optimiser for the fast / consistent / safe profiles
    analytic    closed forms for a Brownian account path
    conduct     conduct-rule checks on a trade list
"""

from rizalgo.propsim.conduct import Violation, check_conduct
from rizalgo.propsim.engine import PathResult, run_days
from rizalgo.propsim.montecarlo import PropSimResult, scenarios, simulate
from rizalgo.propsim.policy import PhasePolicy, Policy
from rizalgo.propsim.sizing import optimise
from rizalgo.propsim.spec import ProgramSpec, is_stale, list_programs, load_program

__all__ = [
    "PathResult",
    "PhasePolicy",
    "Policy",
    "ProgramSpec",
    "PropSimResult",
    "Violation",
    "check_conduct",
    "is_stale",
    "list_programs",
    "load_program",
    "optimise",
    "run_days",
    "scenarios",
    "simulate",
]
