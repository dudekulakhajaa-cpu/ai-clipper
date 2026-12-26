import cv2, json
from rapidfuzz import fuzz
from rapidocr_onnxruntime import RapidOCR


def record(rows, t, seen, names):
    events = []
    for text, confidence in rows:
        norm = " ".join(text.lower().split())
        if len(norm) < 4 or confidence < 0.55:
            continue
        old = next(
            (k for k in seen if t - seen[k] <= 7 and fuzz.ratio(norm, k) > 83), None
        )
        seen[old or norm] = t
        if old:
            continue
        mine = any(norm.startswith(n + " ") for n in names if n)
        events.append(
            dict(
                time=t,
                text=text,
                ocr_confidence=float(confidence),
                possible_player=mine,
            )
        )
    return events


def scan(src, d, o, status, signals, stride):
    reader = RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)
    names = [n.strip().lower() for n in o["names"].split(",")]
    cap = cv2.VideoCapture(str(src))
    x, y, w, h = o["feed"]
    seen = {}
    events = []
    prev = None
    fps = cap.get(cv2.CAP_PROP_FPS)
    for t in range(0, len(signals), stride):
        if t % 30 == 0:
            status(f"Reading HUD {t}/{len(signals)}s")
        for _ in range(max(0, round(t * fps) - int(cap.get(cv2.CAP_PROP_POS_FRAMES)))):
            cap.grab()
        ok, img = cap.read()
        if not ok:
            break
        H, W = img.shape[:2]
        roi = img[int(y * H) : int((y + h) * H), int(x * W) : int((x + w) * W)]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        if prev is not None and cv2.absdiff(gray, prev).mean() < 2:
            continue
        prev = gray
        boxes, _ = reader(roi)
        lines = {}
        for box, text, p in sorted(boxes or [], key=lambda a: a[0][0][0]):
            cy = sum(v[1] for v in box) / 4
            key = next((k for k in lines if abs(cy - k) < H * 0.012), cy)
            lines.setdefault(key, []).append((text, p))
        rows = [
            (" ".join(t for t, p in line), min(p for t, p in line))
            for line in lines.values()
        ]
        for e in record(rows, t, seen, names):
            events.append(e)
            count = sum(a["possible_player"] and t - a["time"] <= 10 for a in events)
            e["possible_sequence"] = count
            signals[t, 0] = max(
                signals[t, 0],
                min(1, 0.7 + count * 0.1) if e["possible_player"] else 0.24,
            )
    cap.release()
    (d / "Analysis/hud.json").write_text(
        json.dumps(events, ensure_ascii=False), encoding="utf8"
    )
