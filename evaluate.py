"""Offline speech evaluation. Provide reviewed reference text in UTF-8 CSV."""

import argparse, csv, json, time, tempfile, unicodedata
from pathlib import Path
from rapidfuzz.distance import Levenshtein
from media import ff
from speech import transcribe


def normalize(value):
    return " ".join(
        "".join(
            c if unicodedata.category(c)[0] in "LMN" else " "
            for c in unicodedata.normalize("NFC", value).casefold()
        ).split()
    )


def metrics(reference, output):
    a, b = normalize(reference), normalize(output)
    if not a:
        raise ValueError("Empty reference")
    return dict(
        wer=Levenshtein.distance(a.split(), b.split()) / len(a.split()),
        cer=Levenshtein.distance(a, b) / len(a),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument(
        "--models",
        nargs="+",
        default=["tiny", "turbo", "large-v3"],
        choices=["tiny", "base", "small", "turbo", "large-v3"],
    )
    parser.add_argument("--output", type=Path, default=Path("evaluation.json"))
    args = parser.parse_args()
    results = []
    with args.manifest.open(encoding="utf-8-sig") as f:
        samples = list(csv.DictReader(f))
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "Transcripts").mkdir()
        for model in args.models:
            for row in samples:
                src = args.manifest.parent / row["file"]
                a, b = float(row["start"]), float(row["end"])
                if a < 0 or a >= b:
                    raise ValueError("Check reference timestamps")
                audio = d / "audio.wav"
                ff(
                    "-ss",
                    a,
                    "-i",
                    src,
                    "-t",
                    b - a,
                    "-vn",
                    "-ar",
                    16000,
                    "-ac",
                    1,
                    audio,
                )
                start = time.monotonic()
                words = transcribe(
                    audio, d, dict(model=model, profile="Balanced"), print, [(0, b - a)]
                )
                text = " ".join(w["text"] for w in words)
                results.append(
                    dict(
                        file=row["file"],
                        language=row["language"],
                        start=a,
                        model=model,
                        text=text,
                        seconds=time.monotonic() - start,
                        **metrics(row["reference"], text),
                    )
                )
                args.output.write_text(
                    json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8"
                )


if __name__ == "__main__":
    main()
