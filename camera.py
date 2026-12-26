import cv2, numpy as np


def detect(proxy, n):
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    cap = cv2.VideoCapture(str(proxy))
    boxes = []
    for t in np.linspace(0, max(0, n - 1), 10):
        cap.set(cv2.CAP_PROP_POS_MSEC, float(t * 1000))
        ok, img = cap.read()
        if not ok:
            continue
        h, w = img.shape[:2]
        for x, y, s, _ in cascade.detectMultiScale(
            cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(24, 24)
        ):
            cx, cy = (x + s / 2) / w, (y + s / 2) / h
            if cx < 0.32 or cx > 0.68:
                boxes.append((cx, cy, s / w))
    cap.release()
    if not boxes:
        return
    group = max(
        (
            [b for b in boxes if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 0.07]
            for a in boxes
        ),
        key=len,
    )
    if len(group) < 3:
        return
    x, y, size = map(float, np.median(group, axis=0))
    width = min(0.42, size * 3)
    height = min(0.6, width * w / h * 0.65)
    return [
        max(0, min(1 - width, x - width / 2)),
        max(0, min(1 - height, y - height * 0.45)),
        width,
        height,
    ]
