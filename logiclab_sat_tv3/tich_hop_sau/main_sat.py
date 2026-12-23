"""Chuong trinh tich hop LogicLab: parser (TV1) -> bang chan ly/phan loai (TV2) -> SAT/DPLL + DNF toi thieu (TV3).

Chay:  python main_sat.py                      (nhap cong thuc khi duoc hoi)
       python main_sat.py "((p -> q) -> p) -> p" --trace --dimacs
"""
import argparse
import sys

from classifier import classify_formula
from logiclab_sat import are_equivalent, check_sat, classify, dnf_to_ast, minimize_formula
from logiclab_sat.formula import variables
from parser import parse_expression
from syntax_tree import print_tree
from truth_table import generate_truth_table

MAX_TABLE_VARS = 10     # bang chan ly va classifier cua nhom duyet 2^n hang
MAX_CROSS_VARS = 16
MAX_DNF_VARS = 12


def print_search_tree(trace, names, level=0):
    """In cay tim kiem DPLL (quyet dinh, lan truyen don vi, literal thuan nhat, ket qua)."""
    def lit(l):
        return ("" if l > 0 else "~") + names.get(abs(l), f"g{abs(l)}")
    head = "ROOT" if trace["decision"] is None else "chon " + lit(trace["decision"])
    extra = []
    if trace.get("units"):
        extra.append("don vi: " + ", ".join(map(lit, trace["units"])))
    if trace.get("pures"):
        extra.append("thuan nhat: " + ", ".join(map(lit, trace["pures"])))
    print("  " * level + f"{head} -> {trace['result']}" + (f"  [{'; '.join(extra)}]" if extra else ""))
    for child in trace["children"]:
        print_search_tree(child, names, level + 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("expression", nargs="?", help="cong thuc logic (neu bo trong se hoi)")
    ap.add_argument("--trace", action="store_true", help="in cay tim kiem DPLL")
    ap.add_argument("--dimacs", action="store_true", help="in CNF (Tseitin) dang DIMACS")
    ap.add_argument("--heuristic", choices=["first", "jw", "moms"], default="jw")
    args = ap.parse_args(argv)
    expression = args.expression if args.expression is not None else input("Nhap cong thuc logic: ")

    try:
        ast = parse_expression(expression)
    except SyntaxError as error:
        print("\nLoi cu phap:", error)
        return 1
    names = variables(ast)
    print("\nBieu thuc hop le!")
    print("\nCAY CU PHAP:")
    print_tree(ast)

    if len(names) <= MAX_TABLE_VARS:
        print("\nBANG CHAN LY:")
        generate_truth_table(ast)
    else:
        print(f"\n(Bo qua bang chan ly: {len(names)} bien > {MAX_TABLE_VARS})")

    answer = check_sat(ast, heuristic=args.heuristic, record_trace=args.trace)
    enc = answer.encoding
    print("\nMA HOA CNF (TSEITIN):")
    print(f"  {enc.num_primary} bien goc + {enc.num_vars - enc.num_primary} bien phu, {len(enc.cnf)} menh de")
    if args.dimacs:
        print(enc.dimacs())

    r = answer.result
    print(f"\nGIAI SAT BANG DPLL (heuristic={args.heuristic}):")
    print(f"  Ket qua: {answer.status}")
    if answer.sat:
        print("  Mo hinh: " + ", ".join(f"{k}={'T' if v else 'F'}" for k, v in answer.model.items()))
    print(f"  So nut: {r.nodes} | quyet dinh: {r.decisions} | don vi: {r.unit_props} | thuan nhat: {r.pure_lits}")
    if args.trace:
        print("\nCAY TIM KIEM DPLL:")
        print_search_tree(r.trace, {i: n for n, i in enc.var_map.items()})

    print("\nPHAN LOAI:")
    label = classify(ast, heuristic=args.heuristic)
    print(" ", label, "(bang DPLL)")
    if len(names) <= MAX_CROSS_VARS:
        theirs = classify_formula(ast)
        print(" ", theirs, "(bang chan ly)")
        print("  Doi chieu:", "KHOP" if theirs == label else "KHAC BIET - kiem tra lai!")
    else:
        print(f"  (Khong doi chieu voi bang chan ly: {len(names)} bien > {MAX_CROSS_VARS})")

    print("\nDNF TOI THIEU (Quine-McCluskey):")
    if len(names) <= MAX_DNF_VARS:
        m = minimize_formula(ast, style="ascii")
        print(" ", m.expression)
        print("  So so hang, so literal:", m.result.cost,
              "| da chung nhan toi uu" if m.result.certified_optimal else "| CHUA chung nhan toi uu")
        same = are_equivalent(ast, dnf_to_ast(m.result.terms, m.names))
        print("  Kiem tra tuong duong bang SAT:", "DUNG" if same else "SAI")
    else:
        print(f"  (Bo qua: {len(names)} bien > {MAX_DNF_VARS})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
