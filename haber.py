# Günde iki kez GitHub'da çalışır: haber başlıklarını çeker, ilgisizleri eler, data.json dosyasına ekler.
import json, re, sys, hashlib, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
TR = timezone(timedelta(hours=3)); NOW = datetime.now(timezone.utc)
G = lambda q: 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': q + ' when:4d', 'hl': 'tr', 'gl': 'TR', 'ceid': 'TR:tr'})
BILINEN = '''aa.com.tr trthaber.com ntv.com.tr hurriyet.com.tr milliyet.com.tr haberturk.com yenisafak.com karar.com memurlar.net
medimagazin.com.tr isinolsa.com sabah.com.tr cnnturk.com sozcu.com.tr cumhuriyet.com.tr dha.com.tr iha.com.tr haber7.com kamuajans.com'''.split()
bilinen = lambda h: h.endswith('.gov.tr') or any(h == b or h.endswith('.' + b) for b in BILINEN)
SITE = lambda q, L: G(q + ' (' + ' OR '.join('site:' + x for x in L) + ')')
KAYNAK = [('Bilinen siteler 1', SITE('hemşire alımı', BILINEN[:10])), ('Bilinen siteler 2', SITE('hemşire alımı', BILINEN[10:])), ('Resmî siteler', SITE('sağlık personeli', ['saglik.gov.tr', 'osym.gov.tr', 'ilan.gov.tr'])),
  ('Arama: hemşire alımı', G('hemşire alımı')), ('Arama: Sağlık Bakanlığı personel', G('Sağlık Bakanlığı sözleşmeli personel alımı')),
  ('Arama: ÖSYM sağlık tercih', G('ÖSYM sağlık personeli tercih kılavuzu')), ('Arama: şehir hastanesi', G('şehir hastanesi hemşire kadro')),
  ('Anadolu Ajansı', 'https://www.aa.com.tr/tr/rss/default?cat=guncel'),
  ('TRT Haber', 'https://www.trthaber.com/manset_articles.rss'), ('NTV', 'https://www.ntv.com.tr/turkiye.rss')]
low = lambda s: s.replace('İ', 'i').replace('I', 'ı').lower()
ALIM = r'alım|alac|alıyor|atama|kadro|tercih|kpss|ilan|başvuru|sözleşmeli|yerleştirme'
def uygun(t):
    t = low(t)
    if '?' in t or '!' in t or re.search(r'genelge|muayenehane|tabip|nitelik kod|\b20(1\d|2[0-5])\b(?!.{0,6}kpss)|işçi|merak edilen|heyecan|öldü|darp|dava|gözaltı|tutuk|kaza|hayatını|saldır|cinayet|öğrenci alım|ebys|azerbaycan|almanya', t): return False
    if re.search(r'hemşire', t) and re.search(ALIM, t): return True
    if re.search(r'sağlık bakanlığı|sağlık personeli|memişoğlu', t) and re.search(ALIM, t): return True
    if re.search(r'kpss', t) and re.search(r'tercih|yerleştirme|kılavuz', t): return True
    return bool(re.search(r'şehir hastanesi', t) and re.search(r'açıl|kadro|personel|hizmete', t))
def tur(t):
    t = low(t)
    return 'Tarih' if re.search(r'tercih|kılavuz|takvim|son gün|başladı|başlıyor', t) else 'Hastane' if re.search(r'şehir hastanesi|yeni hastane', t) else 'Kadro'
kel = lambda t: {w[:6] for w in re.findall(r'[\wçğıöşü]+', low(t)) if len(w) > 2}
sayi = lambda t: {re.sub(r'\.', '', x) for x in re.findall(r'\d+(?:\.\d+)*(?: bin)?(?: \d{3})?', low(t))} - {'2026', '2027'}
GENEL = kel('üniversitesi üniversite hemşire hemşirelik alacak alıyor alım alımı alımları personel personeli sağlık bakanlığı sözleşmeli kadro kadrolu başvuru başvuruları ilan ilanı yeni için')
def benzer(a, b):
    sa, sb, ka, kb = sayi(a), sayi(b), kel(a), kel(b); oa, ob = ka - GENEL, kb - GENEL
    if sa and sb: return any('bin' in x for x in sa & sb) or bool(sa & sb and (oa & ob - {x[:6] for x in sa} or not oa or not ob))
    if oa and ob and not oa & ob: return False
    return bool(ka and kb) and len(ka & kb) / min(len(ka), len(kb)) >= .6
def oku(ad, xml):
    out = []
    for i in ET.fromstring(xml).iter('item'):
        g = lambda k: (i.findtext(k) or '').strip()
        t, u, s = re.sub(r'<[^>]+>', '', g('title')), g('link'), i.find('source')
        kay, host = ad, urllib.parse.urlparse(u).hostname or ''
        if s is not None and s.text:
            kay = s.text.strip(); host = urllib.parse.urlparse(s.get('url') or '').hostname or ''
            if t.endswith(' - ' + kay): t = t[:-len(kay) - 3]
        try:
            d = parsedate_to_datetime(g('pubDate')); d = d if d.tzinfo else d.replace(tzinfo=TR)
        except Exception: continue
        if u.startswith('https://') and timedelta(hours=-3) < NOW - d < timedelta(days=4) and bilinen(host) and uygun(t):
            out.append({'date': d.astimezone(TR).strftime('%Y-%m-%d'), 'title': t[:140], 'summary': '', 'source': kay, 'official': host.endswith('.gov.tr'), 'tag': tur(t), 'url': u, 'host': host, '_d': d.timestamp()})
    return out
def cek(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'atama-haber/1.0 (kisisel RSS okuyucu)'}), timeout=25) as r: return r.read(4_000_000)
def ekle(D, yeni):
    eski = [e for e in D.get('news', []) if not str(e.get('id', '')).startswith('oto-') or (bilinen(e.get('host', '')) and uygun(e['title']))]; n = 0
    for x in sorted(yeni, key=lambda x: (not x['official'], -x['_d'])):
        if n >= 8 or any(x['url'] == e.get('url') or benzer(x['title'], e['title']) for e in eski): continue
        x.pop('_d'); eski.append({'id': 'oto-' + hashlib.sha1(x['url'].encode()).hexdigest()[:10], **x}); n += 1
    sinir = (NOW - timedelta(days=45)).strftime('%Y-%m-%d')
    D['news'] = sorted([e for e in eski if not (str(e.get('id', '')).startswith('oto-') and e['date'] < sinir)], key=lambda e: e['date'], reverse=True)[:120]
    return n
if __name__ == '__main__':
    yeni, ok = [], 0
    for ad, u in KAYNAK:
        try: L = oku(ad, cek(u)); ok += 1; yeni += L; print('TAMAM', ad, len(L), 'uygun haber')
        except Exception as e: print('OLMADI', ad, type(e).__name__, e)
    if not ok: sys.exit('Hiçbir kaynağa ulaşılamadı, dosya değişmedi.')
    D = json.load(open('data.json', encoding='utf-8')); n = ekle(D, yeni)
    D['meta']['checkedAt'] = NOW.strftime('%Y-%m-%dT%H:%M:%SZ')
    json.dump(D, open('data.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('Eklenen:', n, 'Toplam:', len(D['news'])); [print(' -', x['date'], x['source'], '|', x['title']) for x in D['news']]
