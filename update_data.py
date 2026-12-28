#!/usr/bin/env python3
"""Cập nhật số đo CHÍNH THỨC (cơ quan nhà nước) cho bản đồ Kiên Lương.

Nguồn: Hệ thống giám sát thiên tai Việt Nam – VNDMS (Cục Quản lý đê điều và PCTT),
https://vndms.gov.vn – tổng hợp số đo trạm Khí tượng / Thủy văn của ngành KTTV.
VNDMS không cho phép trình duyệt đọc chéo (không có CORS), nên script này lấy dữ liệu
trên máy chủ rồi ghi đè khối dữ liệu nhúng trong index.html.

Cách dùng:
    python3 update_data.py                 # cập nhật index.html cùng thư mục
    python3 update_data.py --html path/to/index.html --radius 100 --json official.json
Lên lịch (ví dụ mỗi giờ, phút 10):
    10 * * * * cd /workspace/kienluong-map && /usr/bin/python3 update_data.py >> update.log 2>&1

Không tạo/ước lượng số liệu: trạm nào VNDMS ghi "Không có số liệu" thì để value = null.
Chỉ giữ nguồn của cơ quan nhà nước (KT, TV, KTTV, Cục QLĐĐ&PCTT); bỏ Vrain/WeatherPlus/Nhân dân.
"""
import argparse, datetime as dt, json, math, os, re, ssl, sys, urllib.parse, urllib.request, html

BASE = "https://vndms.gov.vn"
PIN = (10.230439, 104.665304)
TZ = dt.timezone(dt.timedelta(hours=7))
HDR = {"X-Requested-With": "XMLHttpRequest", "Referer": BASE + "/",
       "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36",
       "Accept": "application/json, text/javascript, */*; q=0.01"}
LAYERS = [  # (kind, url, nhãn nguồn)
    ("rain", "/warning_rain?lv1=0&lv2=10000&types=1", "Trạm Khí tượng – ngành KTTV"),
    ("rain", "/warning_rain?lv1=0&lv2=10000&types=5", "Trạm Thủy văn – ngành KTTV"),
    ("rain", "/warning_rain?lv1=0&lv2=10000&types=7", "Cục QLĐĐ & PCTT"),
    ("wl",   "/water_level?lv=0", "Trạm Thủy văn – ngành KTTV"),
    ("temp", "/nhietdo_kt?lv1=-50&lv2=100", "Trạm Khí tượng – ngành KTTV"),
    ("wind", "/warning_wind?lv1=0&lv2=200&types=1", "Trạm Khí tượng – ngành KTTV"),
]
OK_PROV = ("An Giang", "Kiên Giang")
CTX = ssl.create_default_context()

def req(path, data=None, timeout=60):
    body = urllib.parse.urlencode(data).encode() if data else None
    r = urllib.request.Request(BASE + path, data=body, headers=HDR)
    with urllib.request.urlopen(r, timeout=timeout, context=CTX) as f:
        return json.loads(f.read().decode("utf-8"))

def km(lat, lon):
    return 111.2 * math.hypot(lat - PIN[0], (lon - PIN[1]) * math.cos(math.radians(PIN[0])))

def mk_time(h, d, m, now):
    y = now.year - (1 if m > now.month + 1 else 0)
    try:
        return dt.datetime(y, m, d, h % 24, tzinfo=TZ)
    except ValueError:
        return None

def parse_label_time(lbl, now):  # "19h 9/11" / "19h\n9/11"
    m = re.search(r"(\d{1,2})h\s*(\d{1,2})/(\d{1,2})", lbl or "")
    return mk_time(int(m.group(1)), int(m.group(2)), int(m.group(3)), now) if m else None

def field(text, name):
    m = re.search(name + r":\s*\|?\s*([^|]+?)\s*(?:\||$)", text)
    return m.group(1).strip() if m else None

def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--html", default=os.path.join(here, "index.html"))
    ap.add_argument("--radius", type=float, default=100.0, help="bán kính lọc trạm quanh điểm ghim (km)")
    ap.add_argument("--json", default=os.path.join(here, "official.json"),
                    help="ghi thêm file JSON (ứng dụng tự đọc nếu phục vụ cùng thư mục qua http); '' để bỏ")
    a = ap.parse_args()
    now = dt.datetime.now(TZ)
    stations, errors = [], []
    for kind, url, src_label in LAYERS:
        try:
            fc = req(url)
        except Exception as e:
            errors.append(f"{url}: {e}"); continue
        for f in fc.get("features", []):
            lon, lat = f["geometry"]["coordinates"][:2]
            dist = km(lat, lon)
            if dist > a.radius:
                continue
            p = f["properties"]; raw = p.get("popupInfo", "")
            text = " | ".join(t.strip() for t in re.sub(r"<[^>]+>", "|", html.unescape(raw)).split("|") if t.strip())
            prov = field(text, "Địa điểm")
            if (prov and not any(x in prov for x in OK_PROV)) or (not prov and kind in ("rain", "wl")):
                continue  # loại trạm có tọa độ không khớp tỉnh (lỗi dữ liệu nguồn)
            oc = re.search(r"showStationInfo\(`([^`]*)`,`([^`]*)`", raw)
            st = {"kind": kind, "name": p.get("label"), "code": field(text, "Mã trạm"), "province": prov,
                  "river": field(text, "Sông"), "agency": field(text, "Nguồn"), "source_label": src_label,
                  "lat": round(lat, 5), "lon": round(lon, 5), "dist_km": round(dist, 1),
                  "detail_id": oc.group(1) if oc else None, "detail_src": oc.group(2) if oc else None,
                  "value": None, "unit": None, "obs_time": None, "series": None, "alarm": None,
                  "rain24": None, "rain3d": None, "rain7d": None}
            if kind == "wl":
                m = re.search(r"Mực nước\s*\(([-\d.]+)\(m\)\s*(\d{1,2})-(\d{1,2})/(\d{1,2})\)", text)
                if m:
                    st.update(value=float(m.group(1)), unit="m")
                    t = mk_time(int(m.group(2)), int(m.group(3)), int(m.group(4)), now); st["obs_time"] = t.isoformat() if t else None
            elif kind in ("temp", "wind"):
                m = re.search(r"\(([-\d.]+)\(([^)]+)\)\s*(\d{1,2})-(\d{1,2})/(\d{1,2})\)", text)
                if m:
                    st.update(value=float(m.group(1)), unit=m.group(2))
                    t = mk_time(int(m.group(3)), int(m.group(4)), int(m.group(5)), now); st["obs_time"] = t.isoformat() if t else None
            elif kind == "rain":
                m = re.search(r"([\d.]+)mm \(24\),\s*([\d.]+)mm \(3 ngày\),\s*([\d.]+)mm \(7 ngày\)", text)
                if m:
                    st.update(rain24=float(m.group(1)), rain3d=float(m.group(2)), rain7d=float(m.group(3)), value=float(m.group(1)), unit="mm/24h")
            # chi tiết: chuỗi số đo có giờ + mức báo động
            if st["detail_id"] and kind in ("rain", "wl"):
                try:
                    d = req("/home/detailRain", {"id": st["detail_id"], "source": st["detail_src"], "timeSelect": "1"}, timeout=40)
                    if d:
                        labels = [x.strip() for x in (d.get("labels") or "").split(",") if x.strip()]
                        vals = [x.strip() for x in (d.get("value") or "").split(",")]
                        ser = []
                        for l, v in zip(labels, vals):
                            t = parse_label_time(l, now)
                            try: v = float(v)
                            except ValueError: v = None
                            if t: ser.append([t.isoformat(), v])
                        st["series"] = ser or None
                        if ser and not st["obs_time"]:
                            st["obs_time"] = ser[-1][0]
                        al = [d.get("bao_dong1"), d.get("bao_dong2"), d.get("bao_dong3")]
                        def first(x):
                            try: return float(str(x).split(",")[-1])
                            except (TypeError, ValueError): return None
                        al = [first(x) for x in al]
                        st["alarm"] = al if any(x is not None for x in al) else None
                        st["river"] = st["river"] or d.get("river_name")
                except Exception as e:
                    errors.append(f"detail {st['name']}: {e}")
            stations.append(st)
    if not any(x["value"] is not None for x in stations):
        # Không ghi đè dữ liệu cũ bằng dữ liệu rỗng: thoát lỗi để workflow báo đỏ
        print("LỖI: không lấy được số đo nào từ VNDMS; giữ nguyên tệp cũ.", *errors, sep="\n  ", file=sys.stderr)
        sys.exit(2)
    stations.sort(key=lambda s: (s["kind"], s["dist_km"]))
    out = {"fetched_at": now.isoformat(timespec="seconds"), "provider": "VNDMS – Cục Quản lý đê điều và Phòng, chống thiên tai",
           "provider_url": BASE, "radius_km": a.radius, "pin": PIN, "stations": stations, "errors": errors,
           "not_available": ["Độ mặn: VNDMS không có lớp độ mặn công khai (lớp quan trắc lưu vực cần đăng nhập – 401)",
                              "Thủy triều trạm Hà Tiên/Rạch Giá: không có số liệu công khai trên VNDMS tại thời điểm cập nhật"]}
    blob = "/*OFFICIAL_DATA_START*/const OFFICIAL=" + json.dumps(out, ensure_ascii=False) + ";/*OFFICIAL_DATA_END*/"
    s = open(a.html, encoding="utf-8").read()
    s2, n = re.subn(r"/\*OFFICIAL_DATA_START\*/.*?/\*OFFICIAL_DATA_END\*/", lambda m: blob, s, flags=re.S)
    if n != 1:
        sys.exit("Không tìm thấy khối OFFICIAL_DATA trong " + a.html)
    open(a.html, "w", encoding="utf-8").write(s2)
    if a.json:
        json.dump(out, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    have = sum(1 for x in stations if x["value"] is not None)
    print(f"[{out['fetched_at']}] {len(stations)} trạm (có số liệu: {have}); lỗi: {len(errors)}")
    for e in errors: print("  !", e)

if __name__ == "__main__":
    main()
