"""Minimum spanning tree weight, as fast as pure Python allows.

Reads the sole file in /input (<id>.in: "n m" then m lines "u v w",
vertices 0..n-1, 0 <= w < 2**62) and writes one line to /output/<id>.out:
the MST total weight in full precision, or -1 when disconnected.

Design (benchmarked against tuple edges, heap-Kruskal, byte-string sort
keys and regex parsing; this won on every graph shape tried):

* Parse with one C-speed pass: list(map(int, data.split())).
* Pack each edge into a single int, (w << 32) | (u << 16) | v.  Vertices
  fit in 16 bits (n <= 50000), so sorting the packed ints sorts by weight
  first, and the sort compares plain ints instead of tuples.  The weight
  is recovered with e >> 32 only for edges the tree actually takes, so
  the exact big-integer total costs nothing extra.
* Two cheap samples adapt the pipeline to the graph's shape: if more
  than ~5% of sampled edges are self-loops, drop loops while packing
  (they can never join a tree, and skipping them shrinks the sort); if
  more than ~1/6 of sampled packed edges are duplicates, deduplicate
  through a set before sorting.  On graphs without those features both
  checks cost well under a millisecond.
* Kruskal with union by size and iterative path halving (no recursion,
  so a 50k chain is fine), stopping as soon as n-1 edges are taken.
* Header shortcuts: n == 1 answers 0 and m < n-1 answers -1 without
  parsing the edge list at all.
"""

from os import listdir


def solve(data):
    head = data.split(None, 2)
    n = int(head[0])
    m = int(head[1])
    if n == 1:
        return 0
    if m < n - 1:
        return -1

    nums = list(map(int, data.split()))

    # Sample roughly 1000 edges spread over the whole file to decide
    # whether filtering self-loops while packing pays for itself.
    step = 3 * max(1, m // 1000)
    sampled_u = nums[2::step]
    sampled_v = nums[3::step]
    loops = sum(u == v for u, v in zip(sampled_u, sampled_v))
    if loops * 20 > len(sampled_u):
        edges = [
            (w << 32) | (u << 16) | v
            for w, u, v in zip(nums[4::3], nums[2::3], nums[3::3])
            if u != v
        ]
    else:
        edges = [
            (w << 32) | (u << 16) | v
            for w, u, v in zip(nums[4::3], nums[2::3], nums[3::3])
        ]
    del nums

    # Likewise, only pay for a set when repeated edges are common.
    sample = edges[:: max(1, len(edges) // 1000)]
    if len(set(sample)) * 6 < len(sample) * 5:
        edges = list(set(edges))

    edges.sort()

    parent = list(range(n))
    size = [1] * n
    total = 0
    taken = 0
    need = n - 1
    for e in edges:
        u = (e >> 16) & 65535
        v = e & 65535
        if u == v:
            continue
        # Find with path halving; the common case (parent is the root
        # already) skips the loop entirely.
        ru = parent[u]
        if ru != u:
            while parent[ru] != ru:
                parent[ru] = parent[parent[ru]]
                ru = parent[ru]
            parent[u] = ru
        rv = parent[v]
        if rv != v:
            while parent[rv] != rv:
                parent[rv] = parent[parent[rv]]
                rv = parent[rv]
            parent[v] = rv
        if ru != rv:
            if size[ru] < size[rv]:
                ru, rv = rv, ru
            parent[rv] = ru
            size[ru] += size[rv]
            total += e >> 32
            taken += 1
            if taken == need:
                break
    return total if taken == need else -1


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    answer = solve(data)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "w") as f:
        f.write(str(answer) + "\n")


if __name__ == "__main__":
    main()
