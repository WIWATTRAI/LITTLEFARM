"""ข้อต่อท่อน้ำดี PVC ชั้น 13.5 แบบสวม (socket) แทนกล่อง (วิวัฒน์ 29 พ.ย. 2569)

ใช้กับ elements หลังกลับแกน y แล้ว (พิกัดสุดท้ายของ elements.json):
  convert(elements) -> dict ของคอมโพเนนต์ {ชื่อ: {'pos': [...], 'idx': [...], 'legs': [...]}}
  - หาข้อต่อน้ำดีที่เป็นกล่อง (prism วัสดุ 'BIM-ท่อน้ำดี PVC ฟ้า' ชื่อขึ้นต้นด้วย ข้องอ/สามทาง/ข้อต่อลด/ฝาครอบ/สี่ทาง)
  - หาทิศและขนาดท่อที่ต่อเข้าแต่ละปาก จากแนวท่อ/วาล์ว (member) ที่ผ่านจุดกึ่งกลางข้อต่อ หรือข้อต่อข้างเคียงในชุดเดียวกัน
  - ใส่ e['fitting'] = {def, origin, x, y, anchor:'origin'} (geom กล่องเดิมคงไว้ ให้โปรแกรมอื่นที่ยังอ่านกล่องใช้ได้)
รูปทรง (ค่าประมาณ ไม่ใช่ขนาดจากแคตตาล็อกผู้ผลิต): ปากสวมยาว 0.6D+12 มม. หนา max(2.5 มม., 0.09D),
ตัวข้อต่อช่วงกลางรัศมี D/2+0.6t, กึ่งกลางข้องอ/สามทาง/สี่ทางเป็นทรงกลม, ข้อต่อลดเป็นกรวย, ฝาครอบปิดท้ายโค้ง
"""
import math

import numpy as np

FW = {'ข้องอ': 'EL', 'สามทาง': 'TE', 'สามทางลด': 'RT', 'ข้อต่อลด': 'RD', 'ฝาครอบปิดปลายท่อ': 'CAP',
      'ฝาครอบปิดปลายท่อเมน': 'CAP', 'สี่ทางลด': 'RX'}
NEED = {'EL': 2, 'ELR': 2, 'TE': 3, 'RT': 3, 'RD': 2, 'CAP': 1, 'RX': 4}
POD = [0.0222, 0.0267, 0.0422, 0.0603]                    # OD ท่อน้ำดีในโมเดล 1/2", 3/4", 1¼", 2"
SIZE_OD = {'1/2"': 0.0222, '3/4"': 0.0267, '1 1/4"': 0.0422, '2"': 0.0603, '1¼"x1/2"': 0.0422}
LABEL = {0.0222: '1/2', 0.0267: '3/4', 0.0422: '1¼', 0.0603: '2'}
KNAME = {'EL': 'ข้องอ 90°', 'ELR': 'ข้องอ 90° + ข้อต่อลด', 'TE': 'สามทาง', 'TEC': 'สามทาง (ปากตั้งฉาก 3 ทิศ)', 'RT': 'สามทางลด',
         'RD': 'ข้อต่อลด', 'CAP': 'ฝาครอบ', 'RX': 'สี่ทางลด'}
MAT = 'BIM-ท่อน้ำดี PVC ฟ้า'


def is_cw_fit(e):
    g = e['geom']
    return (e['category'] == 'สุขาภิบาล' and g['type'] == 'prism' and e.get('material') == MAT
            and e['name'].split()[0] in FW)


def kind(e):
    w = e['name'].split()[0]
    if w == 'ข้องอ' and 'ข้อต่อลด' in e['name']:
        return 'ELR'
    return FW[w]


def _center(g):
    xs = [q[0] for q in g['poly']]
    ys = [q[1] for q in g['poly']]
    c = np.array([(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, g['z0'] + g['t'] / 2])
    return c, max((max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2, g['t'] / 2)


def _snap(od):
    if od is None:
        return None
    best = min(POD, key=lambda p: abs(p - od))
    return best if abs(best - od) < 0.0015 else None


def detect(elements):
    """คืน {id: {ทิศ(int3): [od หรือ None, ระยะท่อเริ่มจากกึ่งกลาง, id ที่ต่อ]}}"""
    fits = [e for e in elements if is_cw_fit(e)]
    mem = []
    for e in elements:
        if is_cw_fit(e):
            continue
        g = e['geom']
        for p in (g['parts'] if g['type'] == 'multi' else [g]):
            if p['type'] == 'member' and p.get('p0'):
                od = max(p.get('w', 0), p.get('d', 0))
                if od >= 0.008:
                    mem.append((e['id'], p['p0'], p['p1'], od))
    A = np.array([m[1] for m in mem], float)
    B = np.array([m[2] for m in mem], float)
    ab = B - A
    L = np.linalg.norm(ab, axis=1)
    ok = L > 1e-5
    U = np.zeros_like(ab)
    U[ok] = ab[ok] / L[ok, None]
    FC = {f['id']: _center(f['geom']) for f in fits}
    out = {}
    for f in fits:
        c, h = FC[f['id']]
        s = np.einsum('ij,ij->i', c - A, U)
        perp = np.linalg.norm((c - A) - s[:, None] * U, axis=1)
        legs = {}
        for i in np.where(ok & (perp < 0.3 * h))[0]:
            lo, hi = -s[i], L[i] - s[i]
            for sg in (1, -1):
                a_, b_ = (lo, hi) if sg == 1 else (-hi, -lo)
                if b_ > 0.3 * h and a_ < 3.0 * h:
                    v = sg * U[i]
                    d = tuple(int(round(x)) for x in v)
                    if sum(abs(x) for x in d) != 1 or np.dot(v, d) < 0.999:
                        raise ValueError(f'{f["id"]}: ท่อไม่ตรงแนวแกน {v}')
                    st = max(a_, 0.0)
                    if d not in legs or st < legs[d][1]:
                        legs[d] = [mem[i][3], st, mem[i][0]]
        pre = f['id'].split('-')[:3]
        for g in fits:                                   # ข้อต่อชิดกันในชุดเดียวกัน (ข้องอ ↔ ข้อต่อลดหน้ามิเตอร์)
            if g is f or g['id'].split('-')[:3] != pre:
                continue
            v = FC[g['id']][0] - c
            dist = float(np.linalg.norm(v))
            if dist < 1e-6 or dist > 0.12:
                continue
            for ax in range(3):
                for sg in (1, -1):
                    d = [0, 0, 0]
                    d[ax] = sg
                    if np.dot(v / dist, d) > 0.999 and (tuple(d) not in legs or legs[tuple(d)][1] > dist):
                        legs[tuple(d)] = [None, dist, g['id'], dist]
        if len(legs) != NEED[kind(f)]:
            raise ValueError(f'{f["id"]}: พบปาก {len(legs)} ต้องการ {NEED[kind(f)]}')
        out[f['id']] = legs
    return fits, out


def _leg_ods(e, legs):
    """OD ปากแต่ละทิศ: ตามท่อที่ต่อ (ปัดเข้าขนาดท่อในโมเดล) ไม่ได้ (วาล์ว/ข้อต่อข้างเคียง) ใช้ขนาดตามชื่อข้อต่อ"""
    k = kind(e)
    nom = SIZE_OD[e['qty']['size']]
    ods = {}
    for d, v in legs.items():
        od = _snap(v[0])
        if k == 'RD':                                    # ข้อต่อลด 1¼"x1/2" หน้ามิเตอร์: ฝั่งข้องอ = 1¼", ฝั่งบอลวาล์ว = 1/2"
            od = 0.0422 if v[0] is None or (od or 0) >= 0.04 else 0.0222
        ods[d] = od if od else nom
    return ods


def _frame(k, ods):
    D = [np.array(d, float) for d in ods]
    ex = [d for d in ods]
    pairs = [(a, b) for i, a in enumerate(ex) for b in ex[i + 1:] if np.dot(a, b) < -0.5]
    if k == 'CAP' or k == 'RD':
        X = max(ex, key=lambda d: ods[d]) if k == 'RD' else ex[0]
        X = np.array(X, float)
        Y = np.array([0, 0, 1.0]) if abs(X[2]) < 0.5 else np.array([1.0, 0, 0])
        return X, Y, k
    if k in ('EL', 'ELR'):
        a, b = sorted(ex, key=lambda d: -ods[d])
        return np.array(a, float), np.array(b, float), k
    if k in ('TE', 'RT'):
        if not pairs:                                    # ปาก 3 ทิศตั้งฉากกัน (มุมห้อง): X, Y ให้ X×Y = ปากที่ 3
            a, b, c = ex
            if np.dot(np.cross(a, b), c) < 0:
                a, b = b, a
            return np.array(a, float), np.array(b, float), 'TEC'
        a, b = pairs[0]
        br = [d for d in ex if d not in (a, b)][0]
        if ods[b] > ods[a]:
            a, b = b, a
        return np.array(a, float), np.array(br, float), k
    if k == 'RX':
        a, b = pairs[0]
        rest = [d for d in ex if d not in (a, b)]
        if ods[b] > ods[a]:
            a, b = b, a
        Y = max(rest, key=lambda d: ods[d])
        return np.array(a, float), np.array(Y, float), k
    raise ValueError(k)


# ---------- เมช ----------
def _ring(u, r, x, n):
    """จุดวงกลมรัศมี r ตั้งฉากแกน u (หน่วย) ที่ระยะ x"""
    u = np.asarray(u, float)
    a = np.array([0, 0, 1.0]) if abs(u[2]) < 0.9 else np.array([1.0, 0, 0])
    v1 = np.cross(u, a)
    v1 /= np.linalg.norm(v1)
    v2 = np.cross(u, v1)
    return [u * x + r * (math.cos(2 * math.pi * i / n) * v1 + math.sin(2 * math.pi * i / n) * v2) for i in range(n)]


class Mesh:
    def __init__(self):
        self.P, self.T = [], []

    def add_rings(self, rings, cap0=False, cap1=False, c0=None, c1=None):
        """ต่อวงแหวนเรียงกันเป็นผิวท่อ (+ปิดหัวท้ายด้วยจุดกลาง)"""
        n = len(rings[0])
        base = len(self.P)
        for r in rings:
            self.P.extend(r)
        for j in range(len(rings) - 1):
            for i in range(n):
                a, b = base + j * n + i, base + j * n + (i + 1) % n
                c, d = a + n, b + n
                self.T += [(a, b, d), (a, d, c)]
        for cap, cc, j, flip in ((cap0, c0, 0, True), (cap1, c1, len(rings) - 1, False)):
            if cap:
                k = len(self.P)
                self.P.append(np.asarray(cc, float))
                for i in range(n):
                    a, b = base + j * n + i, base + j * n + (i + 1) % n
                    self.T.append((k, b, a) if flip else (k, a, b))

    def sphere(self, r, n):
        m = n // 2
        rings = []
        for j in range(1, m):
            ph = math.pi * j / m
            rings.append([np.array([r * math.sin(ph) * math.cos(2 * math.pi * i / n), r * math.sin(ph) * math.sin(2 * math.pi * i / n), r * math.cos(ph)]) for i in range(n)])
        self.add_rings(rings, cap0=True, cap1=True, c0=[0, 0, r], c1=[0, 0, -r])


def _dims(D):
    t = max(0.0025, 0.09 * D)
    Ls = 0.6 * D + 0.012
    return t, Ls, Ls + 0.55 * D                        # หนาปาก, ความลึกปากสวม, ระยะกึ่งกลางถึงปลาย


def build_mesh(k, legs_local):
    """legs_local = [(u(3), D, Lmax หรือ None)] ในแกนท้องถิ่น (เมตร)"""
    M = Mesh()
    rb_max = 0
    for u, D, lmax in legs_local:
        n = 16 if D < 0.03 else 24
        t, Ls, Le = _dims(D)
        r, rb, rh = D / 2, D / 2 + 0.6 * t, D / 2 + t
        if lmax is not None:
            Le = min(Le, lmax)
        xs = max(Le - Ls, 0.35 * D)
        if k == 'CAP':                                  # ฝาครอบ: ปากสวมทั้งตัว ปิดท้ายด้านหลังกึ่งกลาง
            x0 = -0.25 * D
            M.add_rings([_ring(u, rh * 0.8, x0 - 0.15 * D, n), _ring(u, rh, x0, n), _ring(u, rh, Le - 0.0015, n),
                         _ring(u, rh - 0.35 * t, Le, n), _ring(u, r, Le, n)], cap0=True, c0=np.asarray(u) * (x0 - 0.22 * D))
            continue
        rings = [_ring(u, rb, 0.0, n), _ring(u, rb, xs, n), _ring(u, rh, xs + 0.15 * t, n),
                 _ring(u, rh, Le - 0.0015, n), _ring(u, rh - 0.35 * t, Le, n), _ring(u, r, Le, n)]
        M.add_rings(rings, cap0=True, c0=[0, 0, 0])
        rb_max = max(rb_max, rb)
    if k == 'RD':
        (u1, D1, _), (u2, D2, _) = legs_local
        t1 = _dims(D1)[0]
        t2 = _dims(D2)[0]
        n = 24
        M.add_rings([_ring(u1, D1 / 2 + 0.6 * t1, 0.004, n), _ring(u2, D2 / 2 + 0.6 * t2, 0.25 * D1, n)])
    elif k != 'CAP':
        M.sphere(rb_max * 1.02, 24 if rb_max > 0.016 else 16)
    P = np.round(np.array(M.P), 6)
    return P.reshape(-1).tolist(), [i for tr in M.T for i in tr]


def _ax(u):
    i = [abs(c) for c in u].index(1)
    return ('+' if u[i] > 0 else '-') + 'XYZ'[i]


def convert(elements):
    fits, legs = detect(elements)
    defs, info = {}, {}
    for e in fits:
        k0 = kind(e)
        lg = legs[e['id']]
        ods = _leg_ods(e, lg)
        X, Y, k = _frame(k0, ods)
        Z = np.cross(X, Y)
        loc = []
        for d, od in ods.items():
            v = np.array(d, float)
            u = (int(round(v @ X)), int(round(v @ Y)), int(round(v @ Z)))
            lmax = round(0.5 * lg[d][3], 4) if len(lg[d]) > 3 else None   # ชิดข้อต่ออีกตัว: ยาวได้ครึ่งระยะ
            loc.append((u, round(od, 4), lmax))
        loc.sort(key=lambda q: (-q[1], q[0]))
        sig = ' '.join(_ax(u) + LABEL[od] + ('s' if lm else '') for u, od, lm in loc)
        dn = f'ข้อต่อน้ำดี PVC13.5 {KNAME[k]} [{sig}]'
        if dn not in defs:
            pos, idx = build_mesh(k, [(np.array(u, float), od, lm) for u, od, lm in loc])
            defs[dn] = dict(pos=pos, idx=idx, legs=[[list(u), od, lm] for u, od, lm in loc])
            info[dn] = 0
        info[dn] += 1
        c, _ = _center(e['geom'])
        e['fitting'] = {'def': dn, 'origin': [round(float(x), 4) for x in c], 'x': [int(x) for x in X], 'y': [int(x) for x in Y], 'anchor': 'origin'}
    return defs, info
