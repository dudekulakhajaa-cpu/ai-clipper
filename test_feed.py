from feed import *
import numpy as np


def test_tracking():
    seen = {}
    row = [("Khaja AWP Enemy", 0.92)]
    assert record(row, 0, seen, ["khaja"])[0]["possible_player"]
    assert not record(row, 4, seen, ["khaja"])
    assert not record([("Enemy Khaja", 0.82)], 5, seen, ["khaja"])[0]["possible_player"]
    assert record(row, 14, seen, ["khaja"])


def test_ocr():
    img = np.zeros((120, 560, 3), np.uint8)
    cv2.putText(
        img,
        "ZANY AWP PLAYER",
        (10, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.5,
        (255, 255, 255),
        3,
    )
    rows, _ = RapidOCR(intra_op_num_threads=2)(img)
    assert rows and "ZANY" in rows[0][1].upper()
