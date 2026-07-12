#!/usr/bin/env python3
"""Prepare static assets for the InterASMR GitHub Pages demo."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

DEMO_ROOT = Path(__file__).resolve().parents[1]
ASSETS = DEMO_ROOT / "assets"
FIGS_SRC = Path("/exp/ziyi.yang/youtube_asmr/figs")
TESTSET_ROOT = Path("/exp/leying.zhang/2026-asmr-nonspeech/model_infer/asmr_v3")
BANK_PATH = Path("/exp/ziyi.yang/youtube_asmr/InterASMR_hf/SVO-AQA/test_subset/bank.json")
GT_PATH = Path("/exp/ziyi.yang/youtube_asmr/infer_test/data/infer_test_gt.json")

# Order matches the objective-metrics table + ground truth first in listening UI.
MODELS = [
    ("groundtruth", "Reference audio"),
    ("audioldm_original", "AudioLDM"),
    ("audioldm2_original", "AudioLDM2"),
    ("stable-audio-open_original", "Stable Audio Open"),
    ("stable_audio_3", "Stable Audio 3"),
    ("tango2_original", "Tango2"),
    ("uniflow-audio_original", "UniFlow-Audio"),
]

# object_material (2) + subject_material (2) + verb_mc (2); GT correct on reference audio.
BENCHMARK_QUESTION_IDS = [
    "t2_om__bRctq9rRHI4_4419p614693877551_4532p437369614512",  # object · leather → gen → foam_solid
    "t2_om__UQIEsGQjVjU_366_603",  # object · gold foam_solid (floral foam)
    "t2_sm__-3hxDkxuyD4_167_710",  # subject · textile → gen → foam_solid
    "sm__tool__scratching_____wax__inst0",  # subject · wood → gen wrong
    "t2_vb__sHLvsboM8I4_195_199",  # verb · stirring (GT ✓; 5/6 T2A wrong)
    "t2_vb__2NnjZFbCxG0_757_988",  # verb · tapping glass
]

# Reference audio only; Omni AQA errs even on human-validated GT (LLM evaluator limits).
BENCHMARK_GT_FAILURE_IDS = [
    "t2_vb__9JeGUYyc85c_1863_2211",  # verb · stirring ice (S/O preserved; GT ✗)
    "om__knife__cutting_____inst0",  # object · wax → pred foam_solid
]

MC_EVAL_ROOT = Path("/exp/ziyi.yang/youtube_asmr/infer_test/aqascore/outputs")

MC_ROUTES = [
    ("groundtruth", "Reference audio"),
    ("audioldm_original", "AudioLDM"),
    ("audioldm2_original", "AudioLDM2"),
    ("stable-audio-open_original", "Stable Audio Open"),
    ("stable_audio_3", "Stable Audio 3"),
    ("tango2_original", "Tango2"),
    ("uniflow-audio_original", "UniFlow-Audio"),
    ("audioldm_finetuned", "AudioLDM (FT)"),
    ("sa3_lora", "Stable Audio 3 (FT)"),
    ("tango2_finetune", "Tango2 (FT)"),
    ("uniflow-audio_finetune", "UniFlow-Audio (FT)"),
]

# Matched FT inference roots (one canonical test-time protocol per backbone).
BENCHMARK_AUDIO_ROOTS: dict[str, Path] = {
    "audioldm_finetuned": TESTSET_ROOT / "audioldm_finetuned",
    "sa3_lora": Path(
        "/exp/ziyi.yang/youtube_asmr/finetune_data/experiments/"
        "youtube_asmr_sa3_lora/outputs/test_infer_v3matched"
    ),
    "tango2_finetune": Path(
        "/exp/ziyi.yang/youtube_asmr/finetune_data/experiments/"
        "youtube_asmr_tango2_lora/outputs/test_infer_v3matched_step3000"
    ),
    "uniflow-audio_finetune": Path(
        "/exp/ziyi.yang/youtube_asmr/UniFlow-Audio-large_finetune_audio"
    ),
}

FT_ROUTE_IDS = frozenset(BENCHMARK_AUDIO_ROOTS)

INFERENCE_IDS = [
    "CefKExzqr8A_1500_1758",  # air bubbling water
    "GXycUGSzWII_922_1107",  # bristles brushing mic
    "8fAloN6iKKs_2025_2176p015238095238",  # tool tapping mic
    "B8mQohoYqN0_1184_1257",  # nails scratching wooden surface
    "2NnjZFbCxG0_757_988",  # fingers tapping glass
    "JIoaZT0_jBo_2537p9319727891157_2650",  # hands squeezing soap
    "syF4ET6MnE8_407_515",  # gel pouring mic
    "JIoaZT0_jBo_396_415",  # knife cutting soap
]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--skip-audio", action="store_true", help="Skip ffmpeg MP3 conversion")
    return p.parse_args()


def run_ffmpeg(in_wav: Path, out_mp3: Path) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(in_wav),
        "-ar",
        "48000",
        "-ac",
        "1",
        "-b:a",
        "128k",
        str(out_mp3),
    ]
    subprocess.run(cmd, check=True)


def copy_frame(stem: str, out_dir: Path) -> str | None:
    src = FIGS_SRC / f"{stem}.png"
    if not src.is_file():
        return None
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / f"{stem}.jpg"
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(src),
        "-vf",
        "scale=480:-1",
        "-q:v",
        "3",
        str(dst),
    ]
    subprocess.run(cmd, check=True)
    return f"assets/frames/{stem}.jpg"


def copy_audio_to(stem: str, model_dir: str, out_dir: Path, skip_audio: bool) -> str | None:
    src = TESTSET_ROOT / model_dir / f"{stem}.wav"
    if not src.is_file():
        print(f"[WARN] missing audio: {src}")
        return None
    rel = f"assets/audio/{out_dir.name}/{model_dir}/{stem}.mp3"
    dst = DEMO_ROOT / rel
    if skip_audio:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            shutil.copy2(src, dst.with_suffix(".wav"))
            return rel.replace(".mp3", ".wav")
        return rel
    run_ffmpeg(src, dst)
    return rel


def copy_audio(stem: str, model_dir: str, out_subdir: Path, skip_audio: bool) -> str | None:
    return copy_audio_to(stem, model_dir, out_subdir, skip_audio)


def resolve_benchmark_wav(route_id: str, stem: str) -> Path | None:
    if route_id in BENCHMARK_AUDIO_ROOTS:
        src = BENCHMARK_AUDIO_ROOTS[route_id] / f"{stem}.wav"
    else:
        src = TESTSET_ROOT / route_id / f"{stem}.wav"
    return src if src.is_file() else None


def copy_benchmark_audio(stem: str, route_id: str, out_dir: Path, skip_audio: bool) -> str | None:
    src = resolve_benchmark_wav(route_id, stem)
    if src is None:
        print(f"[WARN] missing benchmark audio: {route_id} / {stem}")
        return None
    rel = f"assets/audio/{out_dir.name}/{route_id}/{stem}.mp3"
    dst = DEMO_ROOT / rel
    if skip_audio:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            shutil.copy2(src, dst.with_suffix(".wav"))
            return rel.replace(".mp3", ".wav")
        return rel
    run_ffmpeg(src, dst)
    return rel


def load_mc_predictions(route: str) -> dict[str, dict]:
    candidates = [
        MC_EVAL_ROOT / route / "mc_eval_lmnorm.json",
        MC_EVAL_ROOT / route / "mc_eval.json",
        MC_EVAL_ROOT / route / "mc_eval_lmnorm_run1.json",
    ]
    for path in candidates:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            return {row["question_id"]: row for row in data["results"]}
    raise SystemExit(f"[ERROR] missing MC eval for {route}")


def load_bank() -> tuple[list[dict], dict[str, dict]]:
    bank = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    by_question_id = {q["question_id"]: q for q in bank["questions"]}
    return bank["questions"], by_question_id


def build_benchmark_sample(
    question_id: str,
    by_question_id: dict[str, dict],
    mc_by_route: dict[str, dict[str, dict]],
    out_audio_dir: Path,
    skip_audio: bool,
    route_filter: list[tuple[str, str]] | None = None,
) -> dict:
    q = by_question_id.get(question_id)
    if not q:
        raise SystemExit(f"[ERROR] benchmark question not found: {question_id}")
    audio_id = q["audio_id"]
    frame = copy_frame(audio_id, ASSETS / "frames")

    routes = []
    for route_id, label in route_filter or MC_ROUTES:
        pred_row = mc_by_route[route_id].get(question_id)
        if not pred_row:
            raise SystemExit(f"[ERROR] missing MC prediction: {route_id} / {question_id}")
        audio = copy_benchmark_audio(audio_id, route_id, out_audio_dir, skip_audio)
        routes.append(
            {
                "id": route_id,
                "label": label,
                "audio": audio,
                "pred": pred_row.get("pred_logprob") or pred_row.get("pred_gen"),
                "correct": bool(pred_row.get("logprob_correct", pred_row.get("gen_correct"))),
                "ft": route_id in FT_ROUTE_IDS,
            }
        )

    return {
        "id": audio_id,
        "question_id": question_id,
        "task": q["task"],
        "caption": q["clip"]["caption"],
        "subject": q["clip"].get("subject", ""),
        "verb": q["clip"].get("verb", ""),
        "object": q["clip"].get("object", ""),
        "prompt": q["prompt"],
        "gold_label": q["gold_label"],
        "gold_value": q.get("gold_value", ""),
        "options": q["options"],
        "frame": frame,
        "routes": routes,
    }


def build_benchmark_samples(by_question_id: dict[str, dict], skip_audio: bool) -> list[dict]:
    mc_by_route = {route: load_mc_predictions(route) for route, _ in MC_ROUTES}
    out_audio_dir = ASSETS / "audio" / "benchmark"
    return [
        build_benchmark_sample(qid, by_question_id, mc_by_route, out_audio_dir, skip_audio)
        for qid in BENCHMARK_QUESTION_IDS
    ]


def build_benchmark_gt_failure_samples(by_question_id: dict[str, dict], skip_audio: bool) -> list[dict]:
    mc_by_route = {route: load_mc_predictions(route) for route, _ in MC_ROUTES}
    out_audio_dir = ASSETS / "audio" / "benchmark"
    gt_only = [MC_ROUTES[0]]
    samples = []
    for question_id in BENCHMARK_GT_FAILURE_IDS:
        sample = build_benchmark_sample(
            question_id, by_question_id, mc_by_route, out_audio_dir, skip_audio, gt_only
        )
        gt_route = sample["routes"][0]
        if gt_route["correct"]:
            raise SystemExit(f"[ERROR] expected GT failure for {question_id}")
        samples.append(sample)
    return samples


def build_inference_samples(skip_audio: bool) -> list[dict]:
    gt_rows = {row["audio_id"]: row for row in json.loads(GT_PATH.read_text())["data"]}
    gt_model_id, _ = MODELS[0]
    samples = []
    for audio_id in INFERENCE_IDS:
        row = gt_rows.get(audio_id)
        if not row:
            raise SystemExit(f"[ERROR] infer_test GT row missing: {audio_id}")
        frame = copy_frame(audio_id, ASSETS / "frames")
        rel = copy_audio(audio_id, gt_model_id, ASSETS / "audio" / "inference", skip_audio)
        if not rel:
            raise SystemExit(f"[ERROR] missing reference audio for {audio_id}")
        samples.append(
            {
                "id": audio_id,
                "caption": row["caption"],
                "subject": row.get("subject", ""),
                "verb": row.get("verb", ""),
                "object": row.get("object", ""),
                "frame": frame,
                "audio": rel,
            }
        )
    return samples


def main() -> int:
    args = parse_args()
    _, by_question_id = load_bank()

    gen_script = DEMO_ROOT / "scripts" / "generate_vocab_trees.py"
    subprocess.run(["python3", str(gen_script)], check=True)

    payload = {
        "models": [{"id": mid, "label": label} for mid, label in MODELS],
        "benchmark_models": [{"id": mid, "label": label, "ft": mid in FT_ROUTE_IDS} for mid, label in MC_ROUTES],
        "benchmark_samples": build_benchmark_samples(by_question_id, args.skip_audio),
        "benchmark_gt_failure_samples": build_benchmark_gt_failure_samples(
            by_question_id, args.skip_audio
        ),
        "inference_samples": build_inference_samples(args.skip_audio),
    }

    data_path = DEMO_ROOT / "data" / "samples.json"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] wrote {data_path}")
    print(f"  models: {len(payload['models'])}")
    print(f"  benchmark: {len(payload['benchmark_samples'])}")
    print(f"  benchmark_gt_failures: {len(payload['benchmark_gt_failure_samples'])}")
    print(f"  inference: {len(payload['inference_samples'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
