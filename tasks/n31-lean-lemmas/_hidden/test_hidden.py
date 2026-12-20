from pathlib import Path
import re

from test_trace import verify


def main():
    # This regex processes only the grader-owned starter. The submitted file is
    # parsed by Lean itself in CheckSource.lean.
    starter = Path(__file__).with_name("Contract.lean").read_text()
    theorem = r"^theorem (\w+) (.*?) :\n    (.*?) := by\n"
    entries = re.findall(theorem, starter, re.MULTILINE | re.DOTALL)
    assert len(entries) == 12
    checks = ["open ReadingTrace (stops widths owner packets)",
              "set_option linter.unusedVariables false"]
    names = []
    for name, binders, conclusion in entries:
        names.append(name)
        checks.append(f"example : ∀ {binders}, {conclusion} := @ReadingTrace.{name}")
    verify(names, "\n".join(checks), ("Contract.lean", "CheckSource.lean"))


if __name__ == "__main__":
    main()
