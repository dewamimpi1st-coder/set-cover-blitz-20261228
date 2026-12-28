import os
import sys

BIT = [1 << i for i in range(40)]


def solve_instance(U, masks):
    full = (1 << U) - 1
    union = 0
    for s in masks:
        union |= s
    if union != full:
        return -1
    # dedupe, drop empty, largest first; drop dominated sets
    uniq = list({s for s in masks if s})
    uniq.sort(key=int.bit_count, reverse=True)
    sets = []
    for s in uniq:
        dominated = False
        for t in sets:
            if s & t == s:
                dominated = True
                break
        if not dominated:
            sets.append(s)
    sizes = [s.bit_count() for s in sets]
    maxsize = sizes[0]
    if maxsize == U:
        return 1
    M = len(sets)
    # element -> indices of sets covering it; packed incidence for chunk gains
    elem_idx = [[] for _ in range(U)]
    packed = [0] * 40
    for i, s in enumerate(sets):
        field = 1 << (8 * i)
        m = s
        while m:
            lsb = m & -m
            e = lsb.bit_length() - 1
            elem_idx[e].append(i)
            packed[e] += field
            m ^= lsb
    degree = [len(elem_idx[e]) for e in range(U)]
    # rarity score per set: sum of 1/degree over its elements
    rarity = [1.0 / degree[e] if degree[e] else 0.0 for e in range(U)]
    set_rarity = []
    for s in sets:
        score = 0.0
        m = s
        while m:
            lsb = m & -m
            score += rarity[lsb.bit_length() - 1]
            m ^= lsb
        set_rarity.append(score)
    # essential elements force their only set
    forced = 0
    uncovered = full
    taken = set()
    for e in range(U):
        if degree[e] == 1:
            i = elem_idx[e][0]
            if i not in taken:
                taken.add(i)
                forced += 1
                uncovered &= ~sets[i]
    if uncovered == 0:
        return forced
    # chunk tables: packed gains for every 5-bit chunk of the uncovered mask.
    # Field i (8 bits) of the sum holds how many uncovered elements set i covers.
    tables = []
    for chunk in range(8):
        base = chunk * 5
        tbl = [0] * 32
        for mask in range(1, 32):
            lsb = mask & -mask
            tbl[mask] = tbl[mask ^ lsb] + packed[base + lsb.bit_length() - 1]
        tables.append(tbl)
    T0, T1, T2, T3, T4, T5, T6, T7 = tables

    def gains_bytes(unc):
        acc = (T0[unc & 31] + T1[(unc >> 5) & 31] + T2[(unc >> 10) & 31]
               + T3[(unc >> 15) & 31] + T4[(unc >> 20) & 31]
               + T5[(unc >> 25) & 31] + T6[(unc >> 30) & 31]
               + T7[(unc >> 35) & 31])
        return acc.to_bytes(M, "little")

    # greedy upper bound
    rem = uncovered
    ub = forced
    while rem:
        gb = gains_bytes(rem)
        rem &= ~sets[gb.index(max(gb))]
        ub += 1
    pop = uncovered.bit_count()
    lb = forced + (pop + maxsize - 1) // maxsize
    acc = 0
    for i, sz in enumerate(sizes):
        acc += sz
        if acc >= pop:
            if forced + i + 1 > lb:
                lb = forced + i + 1
            break
    # root lower bound from the largest gains: fewest gains summing to pop
    gb0 = gains_bytes(uncovered)
    total = 0
    dneed = 0
    for v in range(max(gb0), 0, -1):
        cnt = gb0.count(v)
        if total + cnt * v >= pop:
            dneed += (pop - total + v - 1) // v
            break
        total += cnt * v
        dneed += cnt
    if forced + dneed > lb:
        lb = forced + dneed
    if lb >= ub:
        return ub
    order = sorted(range(U), key=lambda e: degree[e])
    order_pairs = [(BIT[e], e) for e in order]
    failed = {}

    def top_d_sum(gb, mg, d):
        # sum of the d largest gains, via a histogram over gain values
        total = 0
        taken_n = 0
        v = mg
        while v > 0:
            cnt = gb.count(v)
            if taken_n + cnt >= d:
                total += v * (d - taken_n)
                break
            total += v * cnt
            taken_n += cnt
            v -= 1
        return total

    def dfs(unc, d):
        if unc == 0:
            return True
        if d == 0:
            return False
        prev = failed.get(unc)
        if prev is not None and prev >= d:
            return False
        pop = unc.bit_count()
        if pop > d * maxsize:
            failed[unc] = d
            return False
        gb = gains_bytes(unc)
        mg = max(gb)
        if d == 1:
            if mg == pop:
                return True
            failed[unc] = d
            return False
        if pop > d * mg:
            failed[unc] = d
            return False
        # top-d gains bound: d largest gains must reach pop
        if top_d_sum(gb, mg, d) < pop:
            failed[unc] = d
            return False
        # every set in a feasible cover gains at least need new elements
        need = pop - (d - 1) * mg
        if need < 1:
            need = 1
        # branch on one of the rarest uncovered elements, the one with the
        # fewest viable covering sets; zero viable means infeasible
        branch_e = -1
        best = 1000000
        checked = 0
        for bit, e in order_pairs:
            if unc & bit:
                cnt = 0
                for i in elem_idx[e]:
                    if gb[i] >= need:
                        cnt += 1
                if cnt == 0:
                    failed[unc] = d
                    return False
                if cnt < best:
                    best = cnt
                    branch_e = e
                checked += 1
                if checked >= 4:
                    break
        cands = [(gb[i], set_rarity[i], sets[i] & unc)
                 for i in elem_idx[branch_e] if gb[i] >= need]
        cands.sort(reverse=True)
        kept = []
        for _, _, g in cands:
            dominated = False
            for kg in kept:
                if g & kg == g:
                    dominated = True
                    break
            if dominated:
                continue
            kept.append(g)
            if dfs(unc ^ g, d - 1):
                return True
        if d >= 2 and failed.get(unc, -1) < d:
            failed[unc] = d
        return False

    for k in range(lb, ub):
        if dfs(uncovered, k - forced):
            return k
    return ub


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    t = nums[0]
    pos = 1
    out = []
    for _ in range(t):
        U = nums[pos]
        M = nums[pos + 1]
        pos += 2
        masks = []
        for _ in range(M):
            k = nums[pos]
            pos += 1
            mask = 0
            for j in range(pos, pos + k):
                mask |= BIT[nums[j]]
            pos += k
            masks.append(mask)
        out.append(str(solve_instance(U, masks)))
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    try:
        for entry in os.listdir(in_dir):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is None:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))
        return
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    result = solve(data)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
        f.write(result)


if __name__ == "__main__":
    main()
