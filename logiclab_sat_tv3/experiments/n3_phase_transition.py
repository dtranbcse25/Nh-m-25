"""N3: chuyen pha 3-SAT va ho cong thuc PHP tren DPLL cua nhom (tai lap hai bieu do n3_*.png).

  python experiments/n3_phase_transition.py --n 30 40 50 --instances 100
  python experiments/n3_phase_transition.py --php-max 8
Dau ra (thu muc experiments/out/): results_n3_phase.csv, results_n3_php.csv, n3_phase_transition.png, n3_php.png.
Seed co dinh => tai lap duoc. Bieu do dung trung vi + khoang tu phan vi (IQR) va ti le thoa duoc (da kiem tra, M5).
"""
import argparse, csv, os, platform, statistics, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from logiclab_sat import php_cnf, random_3sat
from logiclab_sat.dpll_fast import solve_fast

OUT = os.path.join(os.path.dirname(__file__), "out")
RATIOS = [3.0, 3.5, 3.75, 4.0, 4.15, 4.26, 4.35, 4.5, 4.75, 5.0, 5.5, 6.0]


def med_iqr(xs):
    q = statistics.quantiles(sorted(xs), n=4, method="inclusive")
    return statistics.median(xs), q[0], q[2]


def phase(ns, ratios, instances, seed, heuristic):
    rows = []
    for n in ns:
        for ratio in ratios:
            m = round(ratio * n)
            nodes, sat = [], 0
            for i in range(instances):
                r = solve_fast(random_3sat(n, m, seed + 1000 * n + i), n, heuristic=heuristic, verify=False)
                nodes.append(r.nodes); sat += r.sat
            med, q1, q3 = med_iqr(nodes)
            rows.append(dict(n=n, ratio=ratio, m=m, instances=instances, frac_sat=sat / instances,
                             nodes_median=med, nodes_q1=q1, nodes_q3=q3))
            print(f"n={n:>3} m/n={ratio:<5} SAT={sat / instances:5.2f} nodes median={med:>8.1f} IQR=[{q1:.0f}, {q3:.0f}]")
    return rows


def php(max_holes, heuristic):
    rows, prev = [], None
    for h in range(1, max_holes + 1):
        cnf, n = php_cnf(h)
        r = solve_fast(cnf, n, heuristic=heuristic, verify=False)
        assert r.status == "UNSAT"                      # PHP(h+1, h) luon khong thoa duoc
        rows.append(dict(holes=h, pigeons=h + 1, nodes=r.nodes, growth=(r.nodes / prev if prev else "")))
        print(f"PHP holes={h} pigeons={h + 1}: nodes={r.nodes}" + (f"  (x{r.nodes / prev:.2f})" if prev else ""))
        prev = r.nodes
    return rows


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, nargs="+", default=[30, 40, 50])
    ap.add_argument("--ratios", type=float, nargs="+", default=RATIOS)
    ap.add_argument("--instances", type=int, default=100)
    ap.add_argument("--php-max", type=int, default=8)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--heuristic", choices=["first", "jw"], default="jw")
    ap.add_argument("--no-plot", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    print(f"May: {platform.platform()} | Python {platform.python_version()} | seed={a.seed} | heuristic={a.heuristic}")
    prow = phase(a.n, a.ratios, a.instances, a.seed, a.heuristic)
    hrow = php(a.php_max, a.heuristic) if a.php_max >= 1 else []
    write_csv(os.path.join(OUT, "results_n3_phase.csv"), prow)
    if hrow:
        write_csv(os.path.join(OUT, "results_n3_php.csv"), hrow)
    if a.no_plot:
        return
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    for n in a.n:
        rs = [r for r in prow if r["n"] == n]
        x = [r["ratio"] for r in rs]
        line, = ax1.plot(x, [r["nodes_median"] for r in rs], "o-", label=f"n = {n}")
        ax1.fill_between(x, [r["nodes_q1"] for r in rs], [r["nodes_q3"] for r in rs], alpha=0.15, color=line.get_color())
        ax2.plot(x, [r["frac_sat"] for r in rs], "o-", label=f"n = {n}")
    for ax in (ax1, ax2):
        ax.axvline(4.26, color="red", ls="--", label="m/n ≈ 4,26"); ax.grid(ls=":", alpha=0.6); ax.legend()
        ax.set_xlabel("Tỷ lệ mệnh đề / biến (m / n)")
    ax1.set_yscale("log"); ax1.set_ylabel("Số nút DPLL (trung vị, dải = IQR)")
    ax1.set_title(f"Chuyển pha 3-SAT trên DPLL (N3), {a.instances} mẫu mỗi điểm")
    ax2.set_ylabel("Tỷ lệ công thức thỏa được"); ax2.set_title("Tỷ lệ thỏa được theo m/n")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "n3_phase_transition.png"), dpi=130); plt.close(fig)
    if hrow:
        fig, ax = plt.subplots(figsize=(7, 4.5))
        ax.plot([r["holes"] for r in hrow], [r["nodes"] for r in hrow], "s-", color="crimson", label="DPLL trên PHP")
        ax.set_yscale("log"); ax.grid(ls=":", alpha=0.6, which="both"); ax.legend()
        ax.set_xlabel("n (số lồng; số bồ câu = n + 1)"); ax.set_ylabel("Số nút DPLL (thang log)")
        ax.set_title("Số nút DPLL trên họ PHP (n+1 bồ câu, n lồng)")
        fig.tight_layout(); fig.savefig(os.path.join(OUT, "n3_php.png"), dpi=130); plt.close(fig)
    print("Da ghi ket qua vao", OUT)


if __name__ == "__main__":
    main()
