import argparse
from math import isfinite
import os

from hazard_queue.runner import build_runner


def make_parser():
    parser = argparse.ArgumentParser(prog="hazard-queue")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--profile", default=os.environ.get("HAZARD_WORKER_PROFILE", "deterministic.v1"))
    parser.add_argument("--poll-interval", type=float, default=1.0)
    return parser


def main(argv=None):
    parser = make_parser()
    arguments = parser.parse_args(argv)
    if not isfinite(arguments.poll_interval) or arguments.poll_interval <= 0:
        parser.error("poll interval must be finite and positive")
    runner = build_runner(profile_id=arguments.profile)
    if arguments.once:
        runner.run_once()
    else:
        runner.run_forever(arguments.poll_interval)
    return 0
