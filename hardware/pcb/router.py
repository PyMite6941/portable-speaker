"""
A small two-layer grid router (no outside tools needed).

How it works, in plain words:
  1. The board is cut into a grid of little squares (cells), one grid for the top copper and one for the bottom.
  2. Every pad and every trace already drawn "owns" the cells close to it (closer than the clearance).
  3. To connect two pads, A* search (like a GPS finding a route) walks from cell to cell, only through cells
     that are free or belong to the same net. Going to the other layer costs extra (that's a via).
  4. The route is turned into trace segments and vias, and its cells become owned by that net.
A net with more pins is joined one pin at a time to the part already connected (like a tree).
"""
import heapq, math

FREE, BLOCKED = -1, -2


class Grid:
    def __init__(self, width, height, pitch):
        self.pitch = pitch
        self.nx, self.ny = int(width / pitch) + 1, int(height / pitch) + 1
        # owner[layer][j][i] for each of the two trace widths we use (index = width class)
        self.owner = {}

    def classes(self, widths, clearance):
        self.widths, self.clr = widths, clearance
        for w in widths:
            self.owner[w] = [[[FREE] * self.nx for _ in range(self.ny)] for _ in range(2)]

    def cell(self, x, y):
        return int(round(x / self.pitch)), int(round(y / self.pitch))

    def xy(self, i, j):
        return i * self.pitch, j * self.pitch

    def _mark(self, layer, net, dist_fn, bbox, extra):
        """Mark cells whose distance (dist_fn) to an object is below extra + w/2 + clearance."""
        x0, y0, x1, y1 = bbox
        for w in self.widths:
            reach = extra + w / 2 + self.clr
            g = self.owner[w][layer]
            i0, j0 = max(0, int((x0 - reach) / self.pitch)), max(0, int((y0 - reach) / self.pitch))
            i1, j1 = min(self.nx - 1, int((x1 + reach) / self.pitch) + 1), min(self.ny - 1, int((y1 + reach) / self.pitch) + 1)
            for j in range(j0, j1 + 1):
                row = g[j]
                y = j * self.pitch
                for i in range(i0, i1 + 1):
                    if dist_fn(i * self.pitch, y) < reach:
                        cur = row[i]
                        if cur == FREE:
                            row[i] = net
                        elif cur != net:
                            row[i] = BLOCKED

    def add_circle(self, layers, net, cx, cy, r):
        for L in layers:
            self._mark(L, net, lambda x, y: math.hypot(x - cx, y - cy) - r, (cx - r, cy - r, cx + r, cy + r), 0)

    def add_rect(self, layers, net, cx, cy, hw, hh):
        def d(x, y):
            dx, dy = max(abs(x - cx) - hw, 0), max(abs(y - cy) - hh, 0)
            return math.hypot(dx, dy)
        for L in layers:
            self._mark(L, net, d, (cx - hw, cy - hh, cx + hw, cy + hh), 0)

    def add_segment(self, layer, net, ax, ay, bx, by, width):
        def d(x, y):
            vx, vy = bx - ax, by - ay
            L2 = vx * vx + vy * vy
            t = 0 if L2 == 0 else max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / L2))
            return math.hypot(x - (ax + t * vx), y - (ay + t * vy)) - width / 2
        hw = width / 2
        self._mark(layer, net, d, (min(ax, bx) - hw, min(ay, by) - hw, max(ax, bx) + hw, max(ay, by) + hw), 0)

    def block_outside(self, inside_fn, margin):
        """Cells too close to the board edge (or inside a hole) are blocked for everyone."""
        for w in self.widths:
            reach = margin + w / 2
            for L in range(2):
                g = self.owner[w][L]
                for j in range(self.ny):
                    for i in range(self.nx):
                        if not inside_fn(i * self.pitch, j * self.pitch, reach):
                            g[j][i] = BLOCKED

    def route(self, net, width, sources, targets, via_cost=12, max_steps=400000, soft=None, penalty=25):
        """A* from any source cell (layer, i, j) to any target cell. Returns the path or None."""
        g = self.owner[width]
        tset = set(targets)
        txy = [(i, j) for (_, i, j) in targets]
        def h(i, j):
            return min(math.hypot(i - a, j - b) for a, b in txy) if len(txy) < 40 else 0
        openq, came, cost = [], {}, {}
        for s in sources:
            cost[s] = 0
            heapq.heappush(openq, (h(s[1], s[2]), 0, s))
        moves = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1),
                 (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
        steps = 0
        while openq:
            _, c, cur = heapq.heappop(openq)
            if cur in tset:
                path = [cur]
                while path[-1] in came:
                    path.append(came[path[-1]])
                return path[::-1]
            if c > cost.get(cur, 1e18):
                continue
            steps += 1
            if steps > max_steps:
                return None
            L, i, j = cur
            for di, dj, mc in moves:
                ni, nj = i + di, j + dj
                if not (0 <= ni < self.nx and 0 <= nj < self.ny):
                    continue
                o = g[L][nj][ni]
                extra = 0
                if o != FREE and o != net:
                    if soft is None or soft[L][nj][ni] not in (FREE, net):
                        continue
                    extra = penalty          # someone else's track is here: allowed, but it will be ripped up
                if di and dj:   # diagonal: both side cells must be passable too (no corner cutting)
                    if soft is None:
                        if g[L][j][ni] not in (FREE, net) or g[L][nj][i] not in (FREE, net):
                            continue
                    elif soft[L][j][ni] not in (FREE, net) or soft[L][nj][i] not in (FREE, net):
                        continue
                nxt = (L, ni, nj)
                # small push to keep top traces left-right and bottom traces up-down (fewer crossings)
                bias = 0.15 if (L == 0 and dj and not di) or (L == 1 and di and not dj) else 0
                nc = c + mc + bias + extra
                if nc < cost.get(nxt, 1e18):
                    cost[nxt], came[nxt] = nc, cur
                    heapq.heappush(openq, (nc + h(ni, nj), nc, nxt))
            # via to the other layer (needs room on both layers for a via pad)
            o2 = g[1 - L][j][i]
            vok = o2 in (FREE, net) and self._via_ok(width, net, i, j)
            vextra = 0
            if not vok and soft is not None:
                vg = self.base[self.via_class]
                if soft[1 - L][j][i] in (FREE, net) and vg[0][j][i] in (FREE, net) and vg[1][j][i] in (FREE, net):
                    vok, vextra = True, penalty
            if vok:
                nxt = (1 - L, i, j)
                nc = c + via_cost + vextra
                if nc < cost.get(nxt, 1e18):
                    cost[nxt], came[nxt] = nc, cur
                    heapq.heappush(openq, (nc + h(i, j), nc, nxt))
        return None

    def _via_ok(self, width, net, i, j):
        # a via pad (0.8 mm) is wider than the trace: check the neighbours on both layers too
        g = self.owner[self.via_class]
        return g[0][j][i] in (FREE, net) and g[1][j][i] in (FREE, net)


def simplify(path):
    """Merge cells that go in the same direction into one segment; split where the layer changes."""
    out = [path[0]]
    for k in range(1, len(path) - 1):
        a, b, c = out[-1], path[k], path[k + 1]
        if a[0] != b[0] or b[0] != c[0]:
            out.append(b)
            continue
        d1 = (b[1] - a[1], b[2] - a[2])
        d2 = (c[1] - b[1], c[2] - b[2])
        n1 = max(abs(d1[0]), abs(d1[1])) or 1
        n2 = max(abs(d2[0]), abs(d2[1])) or 1
        if (d1[0] // n1, d1[1] // n1) != (d2[0] // n2, d2[1] // n2):
            out.append(b)
    out.append(path[-1])
    return out
