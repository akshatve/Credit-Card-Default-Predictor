"""Run the whole project: every experiment, then the charts. Takes 1-2 minutes."""

import subprocess
import sys


def start(module):
    """Start a Python file in the background, e.g. experiments.history."""
    return subprocess.Popen([sys.executable, "-W", "ignore", "-m", module], stdout=subprocess.DEVNULL)


def wait_for(module, process):
    if process.wait() != 0:
        sys.exit(f"{module} failed")
    print("Finished", module)


def main():
    # This one runs first because it also downloads the data.
    wait_for("experiments.data_check", start("experiments.data_check"))

    # These don't depend on each other, so run them at the same time.
    modules = [
        "experiments.history",
        "experiments.hidden_defaulters",
        "experiments.explain_model",
        "experiments.fairness",
    ]
    processes = [start(module) for module in modules]
    for module, process in zip(modules, processes):
        wait_for(module, process)

    wait_for("experiments.final_test", start("experiments.final_test"))
    wait_for("make_charts", start("make_charts"))


if __name__ == "__main__":
    main()
