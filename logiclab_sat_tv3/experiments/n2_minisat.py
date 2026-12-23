"""N2: so sánh DPLL tự cài đặt với MiniSat (PySAT) trên 3-SAT ngẫu nhiên.

Ví dụ: python experiments/n2_minisat.py --n 20 30 40 --ratios 3.0 4.26 5.0 --instances 20
Đầu ra: bảng tóm tắt + experiments/results_n2.csv. Seed cố định => tái lập được.
"""
import argparse, csv, os, platform, statistics, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from logiclab_sat import random_3sat, solve

try:
    from pysat.solvers import Minisat22
except ImportError:  # MiniSat chỉ dùng đối chứng
    Minisat22 = None


def med_iqr(xs):
    xs = sorted(xs)
    if len(xs) < 2:
        return xs[0], 0.0
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return statistics.median(xs), q[2] - q[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, nargs="+", default=[20, 30, 40])
    ap.add_argument("--ratios", type=float, nargs="+", default=[3.0, 4.26, 5.0])
    ap.add_argument("--instances", type=int, default=20)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--heuristic", default="jw")
    ap.add_argument("--max-nodes", type=int, default=2_000_000)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "results_n2.csv"))
    a = ap.parse_args()

    print(f"Máy: {platform.platform()} | CPU: {platform.processor() or 'n/a'} | "
          f"Python {platform.python_version()} | seed={a.seed} | heuristic={a.heuristic}")
    if Minisat22 is None:
        print("(Chưa cài python-sat: bỏ qua MiniSat)")
    rows, mismatches = [], 0
    for n in a.n:
        for ratio in a.ratios:
            m = round(ratio * n)
            t_own, nodes, per_node, sat_cnt, unk = [], [], [], 0, 0
            t_ms, dec_ms = [], []
            for i in range(a.instances):
                cnf = random_3sat(n, m, a.seed + 1000 * n + i)
                ts = []
                for _ in range(a.repeats):
                    t0 = time.perf_counter()
                    r = solve(cnf, n, heuristic=a.heuristic, max_nodes=a.max_nodes, verify=False)
                    ts.append(time.perf_counter() - t0)
                if r.status == "UNKNOWN":
                    unk += 1
                    continue
                t = statistics.median(ts)
                t_own.append(t); nodes.append(r.nodes); per_node.append(t / r.nodes)
                sat_cnt += r.sat
                if Minisat22 is not None:
                    tms = []
                    for _ in range(a.repeats):
                        with Minisat22(bootstrap_with=cnf) as s:
                            t0 = time.perf_counter(); ok = s.solve(); tms.append(time.perf_counter() - t0)
                            dec_ms.append(s.accum_stats()["decisions"]) if _ == 0 else None
                    t_ms.append(statistics.median(tms))
                    mismatches += (ok != r.sat)
            if not t_own:
                continue
            mt, it = med_iqr(t_own); mn, inn = med_iqr(nodes); mp, _ = med_iqr(per_node)
            row = dict(n=n, ratio=ratio, m=m, solved=len(t_own), unknown=unk,
                       frac_sat=round(sat_cnt / len(t_own), 3),
                       own_time_med_s=mt, own_time_iqr_s=it, own_nodes_med=mn,
                       own_nodes_iqr=inn, own_time_per_node_s=mp)
            if t_ms:
                row["minisat_time_med_s"] = med_iqr(t_ms)[0]
                row["minisat_decisions_med"] = med_iqr(dec_ms)[0]
            rows.append(row)
            print({k: (f"{v:.3g}" if isinstance(v, float) else v) for k, v in row.items()})
    if rows:
        keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
        with open(a.out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
        print("Đã ghi", a.out, "| sai khác SAT/UNSAT với MiniSat:", mismatches)


if __name__ == "__main__":
    main()
