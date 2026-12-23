"""Module thành viên 3 – LogicLab: SAT/DPLL và tối thiểu hóa DNF (Quine–McCluskey)."""
from .cnf import (brute_force_sat, evaluate, normalize, num_vars_of,
                  parse_dimacs, php_cnf, random_3sat, to_dimacs)
from .dpll import HEURISTICS, Result, solve
from .dpll_fast import solve_fast
from .formula import (CNFTooLarge, Encoding, SatAnswer, are_equivalent, check_sat, classify,
                      dnf_expression, dnf_to_ast, minimize_formula, naive_cnf, tseitin)
from .qm import (DNFResult, brute_force_min_dnf, dnf_to_str, minimize,
                 prime_implicants)

__all__ = [
    "CNFTooLarge", "Encoding", "SatAnswer", "are_equivalent", "check_sat", "classify",
    "dnf_expression", "dnf_to_ast", "minimize_formula", "naive_cnf", "tseitin",
    "brute_force_sat", "evaluate", "normalize", "num_vars_of", "parse_dimacs",
    "php_cnf", "random_3sat", "to_dimacs", "HEURISTICS", "Result", "solve", "solve_fast", "DNFResult",
    "brute_force_min_dnf", "dnf_to_str", "minimize", "prime_implicants",
]
