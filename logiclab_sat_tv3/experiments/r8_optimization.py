"""R8: đo hiệu năng trước/sau tối ưu (dpll.solve  vs  dpll_fast.solve_fast).

Quy trình: (1) profile bản gốc để tìm điểm nóng; (2) tối ưu; (3) đo lại trên cùng dữ liệu.
  python experiments/r8_optimization.py --profile            # xem điểm nóng
  python experiments/r8_optimization.py --n 50 75 100 --instances 20 --repeats 5
"""
import argparse, cProfile, io, os, platform, pstats, statistics, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from logiclab_sat import random_3sat, solve
from logiclab_sat.dpll_fast import solve_fast


def med_iqr(xs):
    q = statistics.quantiles(sorted(xs), n=4, method="inclusive")
    return statistics.median(xs), q[2] - q[0]


def bench(fn, cnf, n, repeats):
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter(); r = fn(cnf, n, verify=False); ts.append(time.perf_counter() - t0)
    return statistics.median(ts), r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, nargs="+", default=[50, 75, 100])
    ap.add_argument("--ratio", type=float, default=4.26)
    ap.add_argument("--instances", type=int, default=20)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--profile", action="store_true")
    a = ap.parse_args()
    print(f"Máy: {platform.platform()} | Python {platform.python_version()} | seed={a.seed}")
    if a.profile:
        cnfs = [random_3sat(75, round(a.ratio * 75), a.seed + i) for i in range(5)]
        pr = cProfile.Profile(); pr.enable()
        for c in cnfs: solve(c, 75, verify=False)
        pr.disable(); s = io.StringIO()
        pstats.Stats(pr, stream=s).sort_stats("tottime").print_stats(6); print(s.getvalue()); return
    print(f"{'n':>4} {'m':>4} | {'trước (s) trung vị [IQR]':>26} | {'sau (s) trung vị [IQR]':>24} | "
          f"{'tăng tốc (trung vị)':>19} | cây tìm kiếm giống nhau")
    for n in a.n:
        m = round(a.ratio * n); t0s, t1s, sp, same = [], [], [], True
        for i in range(a.instances):
            cnf = random_3sat(n, m, a.seed + 1000 * n + i)
            t0, r0 = bench(solve, cnf, n, a.repeats)
            t1, r1 = bench(solve_fast, cnf, n, a.repeats)
            same &= (r0.status, r0.nodes) == (r1.status, r1.nodes)
            t0s.append(t0); t1s.append(t1); sp.append(t0 / t1)
        (m0, i0), (m1, i1) = med_iqr(t0s), med_iqr(t1s)
        print(f"{n:>4} {m:>4} | {m0:>14.4f} [{i0:.4f}] | {m1:>12.4f} [{i1:.4f}] | "
              f"{statistics.median(sp):>17.1f}x | {'có' if same else 'KHÔNG'}")


if __name__ == "__main__":
    main()
