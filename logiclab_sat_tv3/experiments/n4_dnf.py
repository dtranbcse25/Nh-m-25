"""N4: kiểm chứng DNF tối thiểu (QM) bằng vét cạn trên hàm 4 biến; thử ngẫu nhiên đến 10 biến.

  python experiments/n4_dnf.py --mode sample --samples 3000     (nhanh)
  python experiments/n4_dnf.py --mode exhaustive                (mọi 65536 hàm, chậm)
"""
import argparse, os, random, statistics, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from logiclab_sat.qm import brute_force_min_dnf, dnf_points, minimize


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sample", "exhaustive"], default="sample")
    ap.add_argument("--samples", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--max-n", type=int, default=10)
    ap.add_argument("--per-n", type=int, default=20)
    ap.add_argument("--node-limit", type=int, default=200_000)
    a = ap.parse_args()
    rng = random.Random(a.seed)

    funcs = range(1 << 16) if a.mode == "exhaustive" else [rng.randrange(1 << 16) for _ in range(a.samples)]
    bad = cnt = 0
    for f in funcs:
        mins = {m for m in range(16) if (f >> m) & 1}
        r = minimize(mins, 4)
        ok = dnf_points(r.terms, 4) == mins and r.certified_optimal and r.cost == brute_force_min_dnf(mins, 4)
        bad += (not ok); cnt += 1
    print(f"[n=4] {cnt} hàm kiểm chứng với vét cạn: sai {bad}")

    print("[n=5..%d] ngẫu nhiên (đúng hàm + thời gian + chứng nhận tối ưu)" % a.max_n)
    for n in range(5, a.max_n + 1):
        ts, cert, terms = [], 0, []
        for _ in range(a.per_n):
            dens = rng.choice([0.2, 0.5, 0.8])
            mins = {m for m in range(1 << n) if rng.random() < dens}
            t0 = time.perf_counter()
            r = minimize(mins, n, node_limit=a.node_limit)
            ts.append(time.perf_counter() - t0)
            assert dnf_points(r.terms, n) == mins
            cert += r.certified_optimal; terms.append(len(r.terms))
        print(f"  n={n}: thời gian trung vị {statistics.median(ts):.3f}s, "
              f"tối ưu đã chứng nhận {cert}/{a.per_n}, số số hạng trung vị {statistics.median(terms)}")


if __name__ == "__main__":
    main()
