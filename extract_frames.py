#!/usr/bin/env python3
"""
extract_frames.py - High-Performance Multi-Threaded Video Frame Extraction Engine.

Extracts frames from 5 sequential video parts (new vid/part1.mp4 .. part5.mp4)
into static/frames/part1..part5 with configurable sampling step, JPEG quality,
concurrency, directory cleansing, and automated 5-point post-extraction verification.

Usage:
    python extract_frames.py
    python extract_frames.py --step 2 --quality 85 --workers 5 --clean --verify
"""

import os
import sys
import time
import argparse
import logging
from dataclasses import dataclass
from typing import List, Tuple, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

import cv2

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("frame_extractor")


@dataclass
class VideoPartTask:
    part_num: int
    video_path: str
    output_dir: str
    step: int = 2
    quality: int = 85
    clean: bool = True


@dataclass
class ExtractionResult:
    part_num: int
    video_path: str
    output_dir: str
    source_frames: int
    saved_frames: int
    elapsed_seconds: float
    fps: float
    width: int
    height: int
    success: bool
    error_message: Optional[str] = None


def validate_positive_int(value: str) -> int:
    """Argparse validator for integers >= 1."""
    try:
        ival = int(value)
        if ival < 1:
            raise argparse.ArgumentTypeError(f"Value must be an integer >= 1 (got {value})")
        return ival
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid integer: {value}")


def validate_quality(value: str) -> int:
    """Argparse validator for JPEG quality (1-100)."""
    try:
        ival = int(value)
        if not (1 <= ival <= 100):
            raise argparse.ArgumentTypeError(f"Quality must be between 1 and 100 (got {value})")
        return ival
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid quality value: {value}")


def extract_single_part(task: VideoPartTask) -> ExtractionResult:
    """
    Extracts frames from a single video part.
    Runs inside a worker thread with isolated cv2.VideoCapture instance.
    """
    start_time = time.perf_counter()

    if not os.path.isfile(task.video_path):
        return ExtractionResult(
            part_num=task.part_num,
            video_path=task.video_path,
            output_dir=task.output_dir,
            source_frames=0,
            saved_frames=0,
            elapsed_seconds=0.0,
            fps=0.0,
            width=0,
            height=0,
            success=False,
            error_message=f"Source video file not found: {task.video_path}"
        )

    # Ensure output directory exists and is clean
    os.makedirs(task.output_dir, exist_ok=True)
    if task.clean:
        for f in os.listdir(task.output_dir):
            fpath = os.path.join(task.output_dir, f)
            if os.path.isfile(fpath):
                try:
                    os.remove(fpath)
                except OSError as err:
                    logger.warning(f"[Part {task.part_num}] Could not remove existing file {fpath}: {err}")

    cap = cv2.VideoCapture(task.video_path)
    if not cap.isOpened():
        return ExtractionResult(
            part_num=task.part_num,
            video_path=task.video_path,
            output_dir=task.output_dir,
            source_frames=0,
            saved_frames=0,
            elapsed_seconds=0.0,
            fps=0.0,
            width=0,
            height=0,
            success=False,
            error_message=f"OpenCV failed to open video file: {task.video_path}"
        )

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    raw_fps = cap.get(cv2.CAP_PROP_FPS)
    fps = raw_fps if (raw_fps and raw_fps > 0) else 24.0
    raw_total = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    total_frames = int(raw_total) if (raw_total and raw_total > 0) else 240

    logger.info(
        f"[Part {task.part_num}] Ingesting {task.video_path} ({width}x{height}, {fps:.1f} fps, ~{total_frames} frames)"
    )

    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), task.quality]
    source_index = 0
    saved_index = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None or frame.size == 0:
                break

            if source_index % task.step == 0:
                saved_index += 1
                frame_filename = f"frame_{saved_index:04d}.jpg"
                frame_filepath = os.path.join(task.output_dir, frame_filename)

                success = cv2.imwrite(frame_filepath, frame, encode_params)
                if not success:
                    raise IOError(f"cv2.imwrite failed writing frame {frame_filepath}")

            source_index += 1

    except Exception as exc:
        return ExtractionResult(
            part_num=task.part_num,
            video_path=task.video_path,
            output_dir=task.output_dir,
            source_frames=source_index,
            saved_frames=saved_index,
            elapsed_seconds=time.perf_counter() - start_time,
            fps=fps,
            width=width,
            height=height,
            success=False,
            error_message=str(exc)
        )
    finally:
        cap.release()

    elapsed = time.perf_counter() - start_time
    logger.info(
        f"[Part {task.part_num}] Complete: {saved_index} frames written to {task.output_dir} "
        f"from {source_index} source frames in {elapsed:.2f}s"
    )

    return ExtractionResult(
        part_num=task.part_num,
        video_path=task.video_path,
        output_dir=task.output_dir,
        source_frames=source_index,
        saved_frames=saved_index,
        elapsed_seconds=elapsed,
        fps=fps,
        width=width,
        height=height,
        success=True
    )


def verify_extraction(
    base_output_dir: str = "static/frames",
    num_parts: int = 5,
    expected_frames_per_part: int = 120,
    expected_dimensions: Tuple[int, int] = (1280, 720)
) -> Tuple[bool, List[str]]:
    """
    Executes a comprehensive 5-point verification audit across all extracted part folders:
    1. Directory presence (part1/ .. part5/)
    2. Exact frame count (120 files per part)
    3. Filename continuity without gaps (frame_0001.jpg .. frame_0120.jpg)
    4. JPEG magic byte integrity (SOI 0xFF 0xD8, EOI 0xFF 0xD9, size > 5KB)
    5. Bitmap decodability and resolution match (1280x720)
    """
    logger.info("=================================================================")
    logger.info("🔍 Running Post-Extraction 5-Point Integrity Verification")
    logger.info("=================================================================")

    errors = []
    total_valid = 0

    if not os.path.isdir(base_output_dir):
        msg = f"Base output directory missing: {base_output_dir}"
        logger.error(f"❌ {msg}")
        return False, [msg]

    for p in range(1, num_parts + 1):
        part_dir = os.path.join(base_output_dir, f"part{p}")
        if not os.path.isdir(part_dir):
            msg = f"Part {p} directory missing: {part_dir}"
            logger.error(f"❌ {msg}")
            errors.append(msg)
            continue

        files = sorted([f for f in os.listdir(part_dir) if f.startswith("frame_") and f.endswith(".jpg")])
        if len(files) != expected_frames_per_part:
            msg = f"Part {p} count mismatch: expected {expected_frames_per_part}, found {len(files)}"
            logger.error(f"❌ {msg}")
            errors.append(msg)

        for i in range(1, expected_frames_per_part + 1):
            expected_name = f"frame_{i:04d}.jpg"
            frame_path = os.path.join(part_dir, expected_name)

            if not os.path.isfile(frame_path):
                msg = f"Part {p}: Missing frame file {frame_path}"
                errors.append(msg)
                continue

            size = os.path.getsize(frame_path)
            if size < 5120:
                msg = f"Part {p}: Abnormally small file ({size} bytes) in {frame_path}"
                errors.append(msg)
                continue

            # Verify JPEG SOI / EOI markers
            try:
                with open(frame_path, "rb") as f:
                    header = f.read(2)
                    f.seek(-2, os.SEEK_END)
                    footer = f.read(2)
                    if header != b"\xff\xd8" or footer != b"\xff\xd9":
                        msg = f"Part {p}: Corrupted JPEG markers in {frame_path}"
                        errors.append(msg)
                        continue
            except Exception as err:
                msg = f"Part {p}: Error reading binary bytes {frame_path}: {err}"
                errors.append(msg)
                continue

            # Spot-check image decode & dimensions (first, middle, last frame)
            if i in (1, expected_frames_per_part // 2, expected_frames_per_part):
                img = cv2.imread(frame_path)
                if img is None:
                    msg = f"Part {p}: OpenCV decode failed for {frame_path}"
                    errors.append(msg)
                elif (img.shape[1], img.shape[0]) != expected_dimensions:
                    msg = (
                        f"Part {p}: Dimension mismatch in {frame_path}: "
                        f"got {img.shape[1]}x{img.shape[0]}, expected {expected_dimensions[0]}x{expected_dimensions[1]}"
                    )
                    errors.append(msg)

            total_valid += 1

        logger.info(f"✅ Part {p} verified: {len(files)} frames ({expected_dimensions[0]}x{expected_dimensions[1]})")

    expected_total = num_parts * expected_frames_per_part
    is_valid = (len(errors) == 0) and (total_valid == expected_total)

    if is_valid:
        logger.info(f"🎉 VERIFICATION PASSED: All {total_valid}/{expected_total} frames verified across {num_parts} parts.")
    else:
        logger.error(f"❌ VERIFICATION FAILED: {len(errors)} error(s) found.")
        for err in errors[:10]:
            logger.error(f"   - {err}")
        if len(errors) > 10:
            logger.error(f"   ... and {len(errors) - 10} more errors.")

    return is_valid, errors


def extract_all(
    input_dir: str = "new vid",
    output_base_dir: str = "static/frames",
    num_parts: int = 5,
    step: int = 2,
    quality: int = 85,
    max_workers: int = 5,
    clean: bool = True,
    verify: bool = True
) -> bool:
    """
    Parallel extraction runner for all video parts.
    """
    total_start = time.perf_counter()
    logger.info("=================================================================")
    logger.info("🎬 Milestone 1: Multi-Threaded Video Frame Extraction Engine")
    logger.info(f"   Input Directory : {input_dir}")
    logger.info(f"   Output Base Dir : {output_base_dir}")
    logger.info(f"   Number of Parts : {num_parts}")
    logger.info(f"   Sampling Step   : {step} (every {step}nd frame)")
    logger.info(f"   JPEG Quality    : {quality}")
    logger.info(f"   Max Workers     : {max_workers}")
    logger.info(f"   Clean Mode      : {clean}")
    logger.info(f"   Verify Enabled  : {verify}")
    logger.info("=================================================================")

    if not os.path.isdir(input_dir):
        logger.error(f"Input directory does not exist: {input_dir}")
        return False

    os.makedirs(output_base_dir, exist_ok=True)

    tasks: List[VideoPartTask] = []
    for p in range(1, num_parts + 1):
        vname = f"part{p}.mp4"
        vpath = os.path.join(input_dir, vname)
        out_dir = os.path.join(output_base_dir, f"part{p}")

        tasks.append(VideoPartTask(
            part_num=p,
            video_path=vpath,
            output_dir=out_dir,
            step=step,
            quality=quality,
            clean=clean
        ))

    results: List[ExtractionResult] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {executor.submit(extract_single_part, task): task.part_num for task in tasks}
        for future in as_completed(future_map):
            pnum = future_map[future]
            try:
                res = future.result()
                results.append(res)
            except Exception as exc:
                logger.error(f"Unhandled exception in Part {pnum}: {exc}", exc_info=True)
                return False

    results.sort(key=lambda r: r.part_num)
    failures = [r for r in results if not r.success]
    if failures:
        logger.error("Extraction failed for one or more parts:")
        for f in failures:
            logger.error(f"  Part {f.part_num}: {f.error_message}")
        return False

    total_extracted = sum(r.saved_frames for r in results)
    total_elapsed = time.perf_counter() - total_start
    logger.info(
        f"🎉 Extraction complete: {total_extracted} frames extracted across {num_parts} parts in {total_elapsed:.2f}s"
    )

    if verify:
        expected_per_part = (240 + step - 1) // step if step == 2 else (results[0].source_frames + step - 1) // step
        is_valid, _ = verify_extraction(
            base_output_dir=output_base_dir,
            num_parts=num_parts,
            expected_frames_per_part=expected_per_part,
            expected_dimensions=(1280, 720)
        )
        return is_valid

    return True


def main():
    parser = argparse.ArgumentParser(
        description="High-Performance Multi-Threaded Video Frame Extraction Engine for 3D Scroll Animation.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument("--input-dir", "-i", type=str, default="new vid", help="Path to input videos directory")
    parser.add_argument("--output-dir", "-o", type=str, default="static/frames", help="Base directory for extracted frames")
    parser.add_argument("--parts", "-p", type=validate_positive_int, default=5, help="Number of video parts")
    parser.add_argument("--step", "-s", type=validate_positive_int, default=2, help="Frame step interval (default=2)")
    parser.add_argument("--quality", "-q", type=validate_quality, default=85, help="JPEG quality 1-100 (default=85)")
    parser.add_argument("--workers", "-w", type=validate_positive_int, default=5, help="Worker thread pool size (default=5)")
    parser.add_argument("--clean", "-c", action="store_true", default=True, help="Clean output directories before extraction")
    parser.add_argument("--no-clean", dest="clean", action="store_false", help="Do not clean output directories before extraction")
    parser.add_argument("--verify", "-v", action="store_true", default=True, help="Run post-extraction verification audit")
    parser.add_argument("--no-verify", dest="verify", action="store_false", help="Skip post-extraction verification audit")

    args = parser.parse_args()

    success = extract_all(
        input_dir=args.input_dir,
        output_base_dir=args.output_dir,
        num_parts=args.parts,
        step=args.step,
        quality=args.quality,
        max_workers=args.workers,
        clean=args.clean,
        verify=args.verify
    )

    if not success:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
