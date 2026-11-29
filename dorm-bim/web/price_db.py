"""ราคาวัสดุต่อชิ้นงาน สำหรับหน้าเว็บงานระบบ 3D (วิวัฒน์ 30 พ.ย. 2569: คลิกชิ้นงานแล้วแสดงราคาและที่มา)

ฐานราคา = แถวราคาเดียวกับใบราคาใน boq/ (ไม่ได้หาราคาใหม่)
  - สุขาภิบาล: boq/plumb_price.py (R + KEY) จับคู่กับรายการ BOQ จาก boq/plumb_boq.py items(e)
  - ไฟฟ้า: boq/el_price.py (R) จับคู่ด้วยชื่อชิ้นงาน (กฎด้านล่าง)
แถวราคา (ทั้งสองไฟล์) = (หมวด, รายการ, ขนาด, จำนวนBOQ, หน่วยBOQ, ร้าน, สินค้า, ราคา, จำนวนซื้อ, หน่วยซื้อ, ลิงก์, หมายเหตุ)
ใช้: rows, lookup, byid = load(); byid.update({id: element}); lookup(e) -> ([ดัชนีแถวใน rows], id ชิ้นหลัก|None)
"""
import os, re, json

BOQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'boq')


def _src(name):
    return open(os.path.join(BOQ, name), encoding='utf-8').read()


def _plumb():
    s = _src('plumb_price.py')
    g = {}
    exec(s.split("json.dump(R,open('price_rows.json'")[0], g)                # R (แถวราคาเต็ม)
    k = s[s.index("P='ท่อ PVC (ท่อน้ำดี)'"):s.index('assert len(KEY)==len(R)')]
    exec(k, g)                                                                # KEY + แถวท่ออากาศชั้น 5
    b = _src('plumb_boq.py')
    exec(b.split('\nORDER = ')[0], g)                                          # items(e)
    return g['R'], g['KEY'], g['items']


def _elec():
    cwd = os.getcwd(); os.chdir(BOQ)
    try:
        g = {'__file__': os.path.join(BOQ, 'el_price.py')}
        exec(_src('el_price.py').split('# ตรวจว่าทุกรายการ BOQ ถูกใช้')[0], g)
    finally:
        os.chdir(cwd)
    return g['R']


def _row(r, sys_):
    r = list(r)
    bu = r[9]
    if bu == 'แพ็ก10': bu = 'แพ็ก 10 ตัว'
    elif bu == 'แพ็ก' and sys_ == 'san': bu = 'แพ็ก 5 ตัว'
    return [r[1], r[2] or '', r[5] or '', r[6] or '', r[7], bu, r[10] or '', r[11] or '']


# ไฟฟ้า: ชื่อชิ้นงาน -> คำขึ้นต้นของ "รายการ" ในใบราคาไฟฟ้า
def _el_keys(e):
    n = e['name']; q = e.get('qty') or {}
    sz = str(q.get('size', ''))
    if n.startswith('ตู้คอนซูมเมอร์'):
        return ['ตู้คอนซูมเมอร์ RACER', 'ลูกย่อยเซอร์กิตเบรกเกอร์ 1P 10A', 'ลูกย่อยเซอร์กิตเบรกเกอร์ 1P 16A']
    if n.startswith('ตู้ MDB'):
        return ['ตู้ MDB', 'เมนเซอร์กิตเบรกเกอร์ 3P 250AT', 'เซอร์กิตเบรกเกอร์ 3P 63AT', 'เซอร์กิตเบรกเกอร์ 3P 40AT']
    if n.startswith('ตู้ DB'):
        return ['ตู้ DB', 'เซอร์กิตเบรกเกอร์ 3P 63AT']
    if n.startswith('ตู้มิเตอร์ 17'):
        return ['ตู้มิเตอร์ 17', 'เซอร์กิตเบรกเกอร์ 1P 20A', 'มิเตอร์ไฟฟ้า']
    if n.startswith('ตู้มิเตอร์ 4'):
        return ['ตู้มิเตอร์ 4', 'เซอร์กิตเบรกเกอร์ 1P 20A', 'เซอร์กิตเบรกเกอร์ 1P 16A', 'มิเตอร์ไฟฟ้า']
    if n.startswith('สวิตช์ไฟ+เต้ารับ'):
        return ['บล็อกลอย 2x4', 'หน้ากากสำหรับบล็อก', 'สวิตช์ทางเดียว', 'เต้ารับเดี่ยวมีกราวด์']
    if n.startswith('สวิตช์'):
        return ['บล็อกลอย 2x4', 'หน้ากากสำหรับบล็อก', 'สวิตช์ทางเดียว']
    if n.startswith('เต้ารับคู่'):
        return ['เต้ารับคู่มีกราวด์']
    if n.startswith('กล่องพักสาย') or n.startswith('กล่องต่อสาย'):
        return ['กล่องพักสาย PVC ขาว']
    if n.startswith('ก้ามปู'):
        return ['ก้ามปูยึดท่อ PVC ขาว']
    if n.startswith('ท่อร้อยสาย PVC'):
        return ['ท่อร้อยสาย PVC ขาว 20 มม.', 'ข้องอโค้ง 90° PVC ขาว', 'ข้อต่อตรง PVC ขาว', 'ข้อต่อเข้ากล่อง PVC ขาว', 'สามทางมีฝา PVC ขาว', 'ข้องอสั้น PVC ขาว']
    if n.startswith('ท่อ EMT'):
        s = {'EMT 1/2"': '1/2"', 'EMT 1"': '1"', 'EMT 1-1/4"': '1¼"'}.get(sz)
        if not s: return []
        return [f'ท่อ EMT {s}', f'ข้องอ 90° EMT {s}', f'ข้อต่อตรง EMT {s}', f'ข้อต่อเข้ากล่อง EMT {s}', f'แคลมป์ประกับยึดท่อ EMT {s}']
    if n.startswith('รางวายเวย์'):
        return ['รางวายเวย์ 100x100', 'ข้องอวายเวย์', 'สามทางวายเวย์', 'ฝาปิดปลายวายเวย์', 'ชุดแขวนรางวายเวย์']
    if n.startswith('โคมรางตัวยู'):
        return ['โคมรางตัวยู T8']
    if n.startswith('โคม'):
        return ['โคมซาลาเปา LED']
    if n.startswith('พัดลมดูดอากาศ'):
        return ['พัดลมดูดอากาศ']
    return []


def load():
    RP, KEY, items = _plumb()
    RE = _elec()
    rows, pidx, eidx = [], {}, []
    for r, k in zip(RP, KEY):
        key = k if k[0] not in ('H', 'BM') else None
        if key is None: continue                  # แถวข้อต่อตรงในท่อน >4 ม. / บ่อพัก (ไม่ผูกกับชิ้นงานเดียว)
        pidx.setdefault(tuple(key), len(rows)); rows.append(_row(r, 'san'))
    bm = KEY.index(('BM', None, None))
    i_bm = len(rows); rows.append(_row(RP[bm], 'san'))
    for r in RE:
        eidx.append((r[1], len(rows))); rows.append(_row(r, 'el'))

    byid = {}
    PARENT = (('-SUP-A2', '-SUP-A1'), ('-SUP-B2', '-SUP-B1'), ('-SHV-H', '-SHV'), ('-SHK', '-SHH'), ('-SHD', '-SHH'), ('-SHS1', '-SHH'),
              ('-SHS2', '-SHH'), ('-BTP-S', '-BTP'), ('-CTP-S', '-CTP'), ('-V1H', '-V1'), ('-V2H', '-V2'), ('-VH', '-V'), ('-DL', ''), ('-S', ''))

    def parent(e):
        """ชิ้นส่วนย่อย (ด้าม ปากก๊อก หน้าปัด ปีกเหล็กฉาก ฯลฯ) ราคารวมอยู่ในชิ้นหลัก : คืน id ชิ้นหลัก"""
        i = e['id']
        for a, b in PARENT:
            if i.endswith(a) and i[:-len(a)] + b in byid and i[:-len(a)] + b != i:
                return i[:-len(a)] + b
        return None

    def lookup(e, _d=0):
        """คืน (ดัชนีแถวราคา, id ชิ้นหลักถ้าราคารวมอยู่ในชิ้นนั้น)"""
        r = _lookup(e)
        if r or _d: return r, None
        if (e.get('qty') or {}).get('model') == 'KASSA KS-ES1053-1 สแตนเลส':
            k = ('ท่อน้ำทิ้งอ่างล้างหน้า แบบพีแทรป KASSA KS-ES1053-1 30 ซม. สแตนเลส', '30 ซม.', None)
            return ([pidx[k]] if k in pidx else []), None
        p = parent(e)
        if p:
            r2, _ = lookup(byid[p], 1)
            if r2: return r2, p
        return [], None

    def _lookup(e):
        c = e['category']
        if c == 'ไฟฟ้า':
            out = []
            for p in _el_keys(e):
                for nm, j in eidx:
                    if nm.startswith(p) and j not in out:
                        out.append(j); break
            return out
        out = []
        for it in items(e):
            if it[0] == '?': continue
            cat, nm, sz, cls = it[:4]
            if nm.startswith('บ่อพัก'):
                j = i_bm
            else:
                j = None
                for key in ((nm, sz, cls), (nm, sz, None), (nm, None, None), (nm, sz or None, cls or None)):
                    if key in pidx: j = pidx[key]; break
            if j is not None and j not in out: out.append(j)
        return out
    return rows, lookup, byid


if __name__ == '__main__':
    import sys, collections
    EL = json.load(open(sys.argv[1]))['elements']
    rows, lookup, byid = load()
    byid.update({e['id']: e for e in EL})
    miss = collections.Counter(); hit = 0; n = 0
    for e in EL:
        if e['category'] not in ('สุขาภิบาล', 'สุขภัณฑ์', 'ไฟฟ้า'): continue
        n += 1; L, par = lookup(e)
        if L: hit += 1
        else: miss[(e['category'], re.sub(r'[\d.]+', '#', e['name'])[:50])] += 1
    print('rows', len(rows), 'elements', n, 'with price row', hit)
    for k, v in miss.most_common(40): print(v, k)
