"""ก๊อกล้างห้อง (CTP) และวาล์วอ่างล้างหน้า (LAVV) ในห้องน้ำห้องพัก รูปทรงตามสินค้าจริง (วิวัฒน์ 29 พ.ย. 2569)

รุ่นตาม BOQ (ไทวัสดุ):
  - ก๊อกล้างพื้น KASSA KS-701-2 ซิงค์ชุบโครเมียม (60434855): ก x ล x ส 2.5 x 11.95 x 9.6 ซม., ปากก๊อก ø2.1 ซม., เกลียว 1/2"
  - สต็อปวาล์ว 1 ทางน้ำออก EIDOSA EI 8291126 สเตนเลส 304 (60440589): 4.8 x 7.4 x 4.8 ซม., เกลียว 1/2"
ขนาดรวมตามหน้าสินค้า ส่วนย่อย (ฝาครอบผนัง ตัวก๊อก ก้านปัด) ประมาณจากรูปสินค้า

แกนท้องถิ่น: X = ออกจากผนังเข้าห้อง (ทิศ p0 -> p1 ของชิ้นเดิม), Z = ขึ้น, Y = Z x X; จุดกำเนิด = ผิวผนัง (p0)
ใส่ e['fitting'] = {def, origin, x, y, anchor:'origin'} แบบเดียวกับข้อต่อน้ำดี (cw_fittings) โปรแกรมเดิมอ่านได้ทันที
"""
import math

import numpy as np

D_CTP = 'ก๊อกล้างพื้น KASSA KS-701-2 (ตัวก๊อก)'
D_CTPS = 'ก๊อกล้างพื้น KASSA KS-701-2 (ปากก๊อก)'
D_LAVV = 'สต็อปวาล์ว EIDOSA EI 8291126'
LAVV_OUT = (0.030, 0.022)            # จุดปลายปากน้ำออก (X, Z) ของวาล์ว ให้สายน้ำดีถักต่อขึ้นก๊อกอ่าง


class M:
    def __init__(self):
        self.P, self.T = [], []

    def tube(self, pts, rs, ref, n=20, cap0=True, cap1=True):
        """ท่อกวาดตามเส้น pts (รัศมี rs) ref = เวกเตอร์อ้างอิงตั้งฉากเส้นทาง (กันวงแหวนบิด)"""
        pts = [np.asarray(p, float) for p in pts]
        ref = np.asarray(ref, float)
        base = len(self.P)
        for i, (p, r) in enumerate(zip(pts, rs)):
            a = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            u = a / np.linalg.norm(a)
            v1 = ref - u * (ref @ u)
            v1 /= np.linalg.norm(v1)
            v2 = np.cross(u, v1)
            self.P += [p + r * (math.cos(2 * math.pi * k / n) * v1 + math.sin(2 * math.pi * k / n) * v2) for k in range(n)]
        m = len(pts)
        for j in range(m - 1):
            for k in range(n):
                a, b = base + j * n + k, base + j * n + (k + 1) % n
                self.T += [(a, b, b + n), (a, b + n, a + n)]
        for cap, j, flip in ((cap0, 0, True), (cap1, m - 1, False)):
            if cap:
                c = len(self.P)
                self.P.append(pts[j])
                for k in range(n):
                    a, b = base + j * n + k, base + j * n + (k + 1) % n
                    self.T.append((c, b, a) if flip else (c, a, b))

    def box(self, lo, hi):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        b = len(self.P)
        self.P += [np.array(v, float) for v in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                                (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
        for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            self.T += [(b + f[0], b + f[1], b + f[2]), (b + f[0], b + f[2], b + f[3])]

    def out(self):
        P = np.round(np.array(self.P), 6)
        return dict(pos=P.reshape(-1).tolist(), idx=[i for t in self.T for i in t])


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def ctp_body():
    m = M()
    m.tube([(-0.012, 0, 0), (0, 0, 0)], [0.0102, 0.0102], Z)                      # เกลียว 1/2" เข้าข้องอในผนัง
    m.tube([(0, 0, 0), (0.004, 0, 0), (0.010, 0, 0)], [0.019, 0.019, 0.0125], Z, n=24)   # ฝาครอบผนัง (จาน) ลาดเข้าตัวก๊อก
    m.tube([(0.010, 0, 0), (0.078, 0, 0)], [0.0125, 0.0125], Z, n=24)             # ตัวก๊อก ø25
    m.tube([(0.066, 0, 0), (0.066, 0, 0.040)], [0.011, 0.011], X, n=20)           # คอวาล์ว (เซรามิกวาล์ว)
    m.tube([(0.066, 0, 0.040), (0.066, 0, 0.050)], [0.0085, 0.0085], X, n=16)     # ฝาคอวาล์ว
    m.tube([(0.066, 0, 0.050), (0.066, 0, 0.054)], [0.0045, 0.0045], X, n=12)     # แกนก้าน
    m.box((0.0625, -0.0125, 0.053), (0.0695, 0.0125, 0.058))                     # ก้านปัดรูปตัว T กว้าง 25 มม. ตามหน้าสินค้า (บนสุด +0.058)
    return m.out()


def ctp_spout():
    m = M()
    R, xe, r = 0.017, 0.078, 0.0105
    pts = [(0.070, 0, 0), (xe, 0, 0)]
    for k in range(1, 9):                                                          # โค้งลง 90° รัศมี 17 มม.
        a = math.pi / 2 * k / 8
        pts.append((xe + R * math.sin(a), 0, -R + R * math.cos(a)))
    pts += [(xe + R, 0, -0.030), (xe + R, 0, -0.033)]
    rs = [r] * (len(pts) - 1) + [0.0112]
    m.tube(pts, rs, Y, n=20)
    m.tube([(xe + R, 0, -0.033), (xe + R, 0, -0.038)], [0.0112, 0.0112], X, n=20, cap1=False)   # ปากก๊อก ø21 (ปลายล่าง -0.038)
    m.tube([(xe + R, 0, -0.038), (xe + R, 0, -0.034)], [0.0085, 0.0085], X, n=20, cap0=False)   # รูน้ำออก
    return m.out()


def lavv():
    m = M()
    m.tube([(-0.012, 0, 0), (0, 0, 0)], [0.0102, 0.0102], Z)                      # เกลียว 1/2" เข้าข้องอในผนัง
    m.tube([(0, 0, 0), (0.003, 0, 0), (0.007, 0, 0), (0.011, 0, 0)], [0.024, 0.024, 0.021, 0.0125], Z, n=32)   # ฝาครอบผนัง ø48 โค้ง
    m.tube([(0.011, 0, 0), (0.056, 0, 0), (0.060, 0, 0), (0.062, 0, 0)], [0.012, 0.012, 0.010, 0.006], Z, n=24)  # ตัววาล์ว ø24 หัวมน
    xo, zt = LAVV_OUT
    m.tube([(xo, 0, 0.006), (xo, 0, 0.014)], [0.0115, 0.0115], X, n=6)            # หกเหลี่ยมปากน้ำออก
    m.tube([(xo, 0, 0.014), (xo, 0, zt)], [0.0095, 0.0095], X, n=16)              # เกลียวน้ำออก 1/2" ชี้ขึ้น ต่อสายน้ำดีถัก
    m.box((0.052, -0.006, 0.004), (0.060, 0.006, 0.020))                          # ก้านปัด (ด้านเดียวกับปากน้ำออก)
    return m.out()


DEFS = {D_CTP: ctp_body(), D_CTPS: ctp_spout(), D_LAVV: lavv()}


def _wall_end(e, pipe):
    """ปลายชิ้นที่ติดผนัง = ปลายที่ใกล้ท่อน้ำดีที่มาต่อ (E-LV / E-CT2) ; คืน (จุดผนัง, จุดปลายในห้อง)"""
    g = e['geom']
    a, b = np.array(g['p0'], float), np.array(g['p1'], float)
    q = [np.array(pipe['geom'][k], float) for k in ('p0', 'p1')]
    da = min(np.linalg.norm(a - x) for x in q)
    db = min(np.linalg.norm(b - x) for x in q)
    return (a, b) if da <= db else (b, a)


def frame(w, r):
    d = r - w
    d[2] = 0
    i = int(np.argmax(np.abs(d)))
    Xw = [0, 0, 0]
    Xw[i] = int(np.sign(d[i]))
    Yw = np.cross([0, 0, 1], Xw).astype(int).tolist()
    return Xw, Yw


def convert(elements, ids=None):
    """ids = ชุด id ที่ให้เปลี่ยน (None = ทุกห้อง) ; คืน (DEFS, จำนวน)"""
    byid = {e['id']: e for e in elements}
    cnt = {D_CTP: 0, D_CTPS: 0, D_LAVV: 0}
    for e in elements:
        eid = e['id']
        if ids is not None and eid not in ids:
            continue
        if not (eid.endswith('-CW-CTP') or eid.endswith('-CW-LAVV')):
            continue
        ctp = eid.endswith('-CTP')
        pre = eid[:eid.rindex('-') + 1]
        w, r = _wall_end(e, byid[pre + ('E-CT2' if ctp else 'E-LV')])
        Xw, Yw = frame(w, r)
        o = [round(float(v), 4) for v in w]
        F = lambda dn: {'def': dn, 'origin': o, 'x': Xw, 'y': Yw, 'anchor': 'origin'}
        if ctp:
            e['fitting'] = F(D_CTP)
            cnt[D_CTP] += 1
            s = byid.get(eid + '-S')
            if s is not None:
                s['fitting'] = F(D_CTPS)
                cnt[D_CTPS] += 1
        else:
            e['fitting'] = F(D_LAVV)
            e['material'] = 'BIM-สแตนเลส'
            cnt[D_LAVV] += 1
            hs = byid.get(pre + 'LAVS')                      # สายน้ำดีถัก: ปลายด้านวาล์ว ย้ายไปที่ปลายปากน้ำออก (ชี้ขึ้น)
            if hs is not None:
                xo, zt = LAVV_OUT
                k = min(('p0', 'p1'), key=lambda k: np.linalg.norm(np.array(hs['geom'][k], float) - r))
                hs['geom'][k] = [round(o[0] + Xw[0] * xo, 4), round(o[1] + Xw[1] * xo, 4), round(o[2] + zt, 4)]
    return DEFS, cnt
