
from __future__ import annotations

import argparse
import importlib
import json
import re
import subprocess
import sys
import unittest
from dataclasses import dataclass, field
from itertools import product
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


# =====================================================================
# 1. BRIDGE / ADAPTER (TV 1 + stub TV 2 + TV 3)
# =====================================================================

@dataclass
class BridgeResult:
    normalized_ast: Any
    variables: List[str]
    warnings: List[str] = field(default_factory=list)


class LogicBridge:
    """Adapter nối AST (TV 1), stub rule_id (TV 2), và logiclab_sat (TV 3)."""

    def __init__(self) -> None:
        self._sat_pkg = self._try_import("logiclab_sat")
        self._fast_mod = self._try_import("logiclab_sat.dpll_fast")

    @staticmethod
    def _try_import(module_name: str) -> Optional[Any]:
        try:
            return importlib.import_module(module_name)
        except Exception:
            return None

    def normalize_ast(self, node: Any, *, flag_false_const: bool = True) -> BridgeResult:
        warnings: List[str] = []
        variables: set[str] = set()

        def walk(cur: Any) -> Any:
            if isinstance(cur, tuple) and len(cur) == 2 and cur[0] == "const":
                val = bool(cur[1])
                if flag_false_const and val is False:
                    warnings.append(
                        "Encountered ('const', False); verify TV 1 TRUE constant mapping."
                    )
                return ("const", val)
            if isinstance(cur, tuple) and len(cur) == 2 and cur[0] == "var":
                name = str(cur[1])
                variables.add(name)
                return ("var", name)
            if isinstance(cur, tuple) and len(cur) == 2 and cur[0] == "not":
                return ("not", walk(cur[1]))
            if isinstance(cur, tuple) and len(cur) == 3:
                op, left, right = cur
                return (str(op).lower(), walk(left), walk(right))
            raise ValueError(f"Unsupported AST node: {cur!r}")

        normalized = walk(node)
        return BridgeResult(
            normalized_ast=normalized,
            variables=sorted(variables),
            warnings=warnings,
        )

    def rewrite_stub(self, expr_id: str, rule_id: str) -> Dict[str, Any]:
        """Stub tạm cho mảng tương đương/CNF/DNF của TV 2."""
        return {
            "status": "STUB_PENDING_TV2",
            "expr_id": expr_id,
            "rule_id": rule_id,
        }

    def solve_cnf(
        self,
        cnf: Sequence[Sequence[int]],
        num_vars: int,
        *,
        heuristic: str = "jw",
        fast: bool = True,
        max_nodes: int = 200_000,
    ) -> Dict[str, Any]:
        if (
            fast
            and heuristic != "moms"
            and self._fast_mod is not None
            and hasattr(self._fast_mod, "solve_fast")
        ):
            res = self._fast_mod.solve_fast(
                cnf, num_vars, heuristic=heuristic, max_nodes=max_nodes
            )
            return self._pack_solver_result("logiclab_sat.dpll_fast", res)

        if self._sat_pkg is not None and hasattr(self._sat_pkg, "solve"):
            res = self._sat_pkg.solve(
                cnf, num_vars=num_vars, heuristic=heuristic, max_nodes=max_nodes
            )
            return self._pack_solver_result("logiclab_sat.dpll", res)

        sat, model, nodes = self._fallback_dpll([list(c) for c in cnf], {})
        return {
            "engine": "fallback_dpll",
            "status": "SAT" if sat else "UNSAT",
            "model": model if sat else None,
            "nodes": nodes,
            "decisions": max(0, nodes - 1),
        }

    @staticmethod
    def _pack_solver_result(engine: str, res: Any) -> Dict[str, Any]:
        return {
            "engine": engine,
            "status": res.status,
            "model": dict(res.model) if getattr(res, "model", None) else None,
            "nodes": res.nodes,
            "decisions": res.decisions,
        }

    def _fallback_dpll(
        self, clauses: List[List[int]], assignment: Dict[int, bool]
    ) -> Tuple[bool, Dict[int, bool], int]:
        nodes = 1
        changed = True
        while changed:
            changed = False
            for clause in clauses:
                unresolved: List[int] = []
                satisfied = False
                for lit in clause:
                    var = abs(lit)
                    val = lit > 0
                    if var in assignment:
                        if assignment[var] == val:
                            satisfied = True
                            break
                    else:
                        unresolved.append(lit)
                if satisfied:
                    continue
                if not unresolved:
                    return False, {}, nodes
                if len(unresolved) == 1:
                    lit = unresolved[0]
                    assignment[abs(lit)] = lit > 0
                    changed = True

        next_var: Optional[int] = None
        for clause in clauses:
            is_sat = any(
                (abs(lit) in assignment and assignment[abs(lit)] == (lit > 0))
                for lit in clause
            )
            if not is_sat:
                for lit in clause:
                    if abs(lit) not in assignment:
                        next_var = abs(lit)
                        break
                if next_var is not None:
                    break

        if next_var is None:
            return True, assignment, nodes

        for val in (True, False):
            branch = dict(assignment)
            branch[next_var] = val
            ok, model, sub_nodes = self._fallback_dpll(clauses, branch)
            nodes += sub_nodes
            if ok:
                return True, model, nodes
        return False, {}, nodes


# =====================================================================
# 2. F6 - LOGIC VỊ TỪ MIỀN HỮU HẠN
# =====================================================================

FolFormula = Tuple[Any, ...]


def eval_fol(
    formula: FolFormula,
    domain: Sequence[str],
    predicates: Dict[str, set[Tuple[str, ...]]],
    env: Optional[Dict[str, str]] = None,
) -> bool:
    env = {} if env is None else env
    kind = formula[0]

    if kind == "bool":
        return bool(formula[1])
    if kind == "pred":
        _, pred_name, terms = formula
        args = tuple(env[t[1]] if t[0] == "var" else t[1] for t in terms)
        return args in predicates.get(pred_name, set())
    if kind == "not":
        return not eval_fol(formula[1], domain, predicates, env)
    if kind == "and":
        return eval_fol(formula[1], domain, predicates, env) and eval_fol(
            formula[2], domain, predicates, env
        )
    if kind == "or":
        return eval_fol(formula[1], domain, predicates, env) or eval_fol(
            formula[2], domain, predicates, env
        )
    if kind == "implies":
        return (not eval_fol(formula[1], domain, predicates, env)) or eval_fol(
            formula[2], domain, predicates, env
        )
    if kind == "iff":
        return eval_fol(formula[1], domain, predicates, env) == eval_fol(
            formula[2], domain, predicates, env
        )
    if kind == "forall":
        _, var_name, body = formula
        for elem in domain:
            nxt = dict(env)
            nxt[var_name] = elem
            if not eval_fol(body, domain, predicates, nxt):
                return False
        return True
    if kind == "exists":
        _, var_name, body = formula
        for elem in domain:
            nxt = dict(env)
            nxt[var_name] = elem
            if eval_fol(body, domain, predicates, nxt):
                return True
        return False
    raise ValueError(f"Unsupported FOL formula: {formula!r}")


def check_fol_validity_finite(
    formula: FolFormula,
    domain: Sequence[str],
    predicates_schema: Dict[str, int],
) -> Dict[str, Any]:
    pred_names = sorted(predicates_schema.keys())
    per_pred_domains: List[List[set[Tuple[str, ...]]]] = []
    for pred in pred_names:
        arity = predicates_schema[pred]
        tuples = list(product(domain, repeat=arity))
        subsets = [
            {t for t, keep in zip(tuples, mask) if keep}
            for mask in product((False, True), repeat=len(tuples))
        ]
        per_pred_domains.append(subsets)

    total = 0
    for combo in product(*per_pred_domains):
        total += 1
        interp = dict(zip(pred_names, combo))
        if not eval_fol(formula, domain, interp):
            return {
                "valid": False,
                "interpretations_checked": total,
                "counterexample": {k: sorted(v) for k, v in interp.items()},
            }
    return {"valid": True, "interpretations_checked": total, "counterexample": None}


# =====================================================================
# 3. F7 - XUẤT & KIỂM CHỨNG LEAN 4
# =====================================================================

FORBIDDEN_LEAN_PATTERNS = (
    re.compile(r"\bsorry\b"),
    re.compile(r"^\s*axiom\b", re.MULTILINE),
)


def scan_lean_source(source: str) -> List[str]:
    issues: List[str] = []
    for idx, line in enumerate(source.splitlines(), start=1):
        for pat in FORBIDDEN_LEAN_PATTERNS:
            if pat.search(line):
                issues.append(f"Line {idx}: forbidden Lean construct ({pat.pattern})")
    return issues


def export_lean_theorem(theorem_name: str, prop_expr: str, tactic: str = "decide") -> str:
    safe_name = re.sub(r"[^A-Za-z0-9_]", "_", theorem_name)
    return (
        "namespace LogicLabExport\n\n"
        f"theorem {safe_name} : {prop_expr} := by\n"
        f"  {tactic}\n\n"
        "end LogicLabExport\n"
    )


def verify_lean_file(lean_path: Path, timeout_sec: int = 30) -> Dict[str, Any]:
    content = lean_path.read_text(encoding="utf-8")
    issues = scan_lean_source(content)
    if issues:
        return {"ok": False, "issues": issues, "lean_exit": None}

    try:
        proc = subprocess.run(
            ["lean", lean_path.name],
            cwd=str(lean_path.parent),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        return {
            "ok": proc.returncode == 0,
            "issues": [],
            "lean_exit": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
        }
    except FileNotFoundError:
        return {
            "ok": False,
            "issues": ["`lean` binary not found in PATH (check elan / v4.22.0)."],
            "lean_exit": None,
        }


# =====================================================================
# 4. F8 - CHẾ ĐỘ LUYỆN TẬP
# =====================================================================

SAMPLE_EXERCISES: List[Dict[str, Any]] = [
    {
        "id": "F8-SAT-01",
        "topic": "sat_dpll",
        "prompt": "Kiểm tra tính thỏa được của CNF [[1, 2], [-1, 2], [1, -2], [-1, -2]].",
        "cnf": [[1, 2], [-1, 2], [1, -2], [-1, -2]],
        "num_vars": 2,
        "expected_status": "UNSAT",
    },
    {
        "id": "F8-QM-01",
        "topic": "dnf_minimization",
        "prompt": "Phân biệt nghiệm tối ưu có chứng nhận (certified_optimal) khi dùng Quine-McCluskey.",
        "requires_certified_optimal": True,
    },
]


def grade_exercise(
    spec: Dict[str, Any], submission: Dict[str, Any], bridge: LogicBridge
) -> Dict[str, Any]:
    topic = spec.get("topic")
    if topic == "sat_dpll":
        res = bridge.solve_cnf(spec["cnf"], int(spec["num_vars"]))
        actual = str(submission.get("status", "")).upper()
        return {
            "id": spec["id"],
            "passed": actual == res["status"],
            "expected": res["status"],
            "actual": actual,
            "engine": res["engine"],
            "nodes": res["nodes"],
        }
    if topic == "dnf_minimization":
        cert = bool(submission.get("certified_optimal", False))
        passed = cert is bool(spec.get("requires_certified_optimal", True))
        return {
            "id": spec["id"],
            "passed": passed,
            "feedback": "OK" if passed else "Missing certified_optimal flag.",
        }
    return {"id": spec.get("id", "unknown"), "passed": False, "feedback": "Unsupported topic."}


# =====================================================================
# 5. XUẤT TỆP BẮT BUỘC TÁCH RỜI & KIỂM THỬ
# =====================================================================

CI_WORKFLOW = """name: ci-tv4
on: [push, pull_request]
jobs:
  python:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python logiclab_tv4.py --test
  lean:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: leanprover/lean-action@v1
        with:
          lake-build: false
          use-github-cache: false
      - run: |
          python -c '
          from pathlib import Path
          import sys
          sys.path.insert(0, ".")
          from logiclab_tv4 import scan_lean_source
          for p in Path(".").rglob("*.lean"):
              issues = scan_lean_source(p.read_text(encoding="utf-8"))
              if issues:
                  raise SystemExit("\\n".join(issues))
          '
          lean logiclab_sat_tv3/lean/DpllLemmas.lean
"""


def unpack_files(root: Path) -> None:
    wf = root / ".github" / "workflows"
    wf.mkdir(parents=True, exist_ok=True)
    (wf / "ci.yml").write_text(CI_WORKFLOW, encoding="utf-8")

    ex = root / "exercises"
    ex.mkdir(parents=True, exist_ok=True)
    (ex / "sample_exercises.json").write_text(
        json.dumps(SAMPLE_EXERCISES, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


class HubTests(unittest.TestCase):
    def test_bridge_and_fallback_sat(self) -> None:
        bridge = LogicBridge()
        norm = bridge.normalize_ast(("and", ("var", "p"), ("const", True)))
        self.assertEqual(norm.variables, ["p"])
        res = bridge.solve_cnf([[1], [-1]], 1, fast=False)
        self.assertEqual(res["status"], "UNSAT")

    def test_fol_eval_and_validity(self) -> None:
        domain = ["a", "b"]
        rel = {("a", "a"), ("b", "b")}
        formula = ("forall", "x", ("exists", "y", ("pred", "R", (("var", "x"), ("var", "y")))))
        self.assertTrue(eval_fol(formula, domain, {"R": rel}))
        check = check_fol_validity_finite(formula, domain, {"R": 2})
        self.assertFalse(check["valid"])

    def test_lean_guard(self) -> None:
        self.assertEqual(scan_lean_source(export_lean_theorem("t_ok", "True")), [])
        self.assertEqual(len(scan_lean_source("theorem t_bad : True := by\n  sorry\n")), 1)

    def test_grader(self) -> None:
        bridge = LogicBridge()
        out = grade_exercise(SAMPLE_EXERCISES[0], {"status": "UNSAT"}, bridge)
        self.assertTrue(out["passed"])


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="LogicLab TV4 hub")
    parser.add_argument("--test", action="store_true", help="Chạy unit test nội bộ")
    parser.add_argument("--unpack", type=Path, help="Xuất CI & bài tập mẫu ra thư mục")
    parser.add_argument("--check-lean", type=Path, help="Quét sorry + chạy lean")
    args = parser.parse_args(argv)

    if args.test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(HubTests)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1
    if args.unpack:
        unpack_files(args.unpack)
        print(f"Unpacked CI & exercises to {args.unpack}")
        return 0
    if args.check_lean:
        report = verify_lean_file(args.check_lean)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())