"""Main camera loop: track the hand, teach or recognise signs, and speak them."""

from __future__ import annotations

import logging

import numpy as np

from .classifier import SignBank
from .config import Config
from .features import landmarks_to_vector
from .speech import Speaker
from .stabilizer import SpeechStabilizer
from .ui import Panel, PanelState

logger = logging.getLogger(__name__)
WINDOW = "Sign Studio"


def open_camera(index: int | None):
    """Open the requested camera, or the first one (0–3) that returns a frame."""
    import cv2

    for i in [index] if index is not None else range(4):
        cap = cv2.VideoCapture(i)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)  # 16:9 avoids a stretched picture on most webcams
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        ok, frame = cap.read()
        if ok:
            logger.info("Using camera %d", i)
            return cap, frame
        cap.release()
    raise RuntimeError("No working camera found. Try --camera 0 or --camera 1.")


def load_hands_module():
    import mediapipe as mp

    try:
        return mp.solutions.hands, mp.solutions.drawing_utils
    except AttributeError:  # some builds only expose the python.solutions path
        from mediapipe.python.solutions import drawing_utils, hands

        return hands, drawing_utils


def run(cfg: Config) -> None:
    import cv2

    mp_hands, mp_draw = load_hands_module()
    bank = SignBank(cfg.model_path, k=cfg.k, threshold=cfg.match_threshold)
    stabilizer = SpeechStabilizer(cfg.stable_frames)
    speaker = Speaker(cfg.language)
    speaker.say("جاهز" if cfg.language == "ar" else "ready")

    cap, frame = open_camera(cfg.camera)

    def fit(f: np.ndarray) -> np.ndarray:
        h, w = f.shape[:2]
        return f if h == cfg.frame_height else cv2.resize(f, (int(w * cfg.frame_height / h), cfg.frame_height))

    panel = Panel(cfg.panel_width, fit(frame).shape[0])
    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    fullscreen = cfg.fullscreen
    if fullscreen:
        cv2.setWindowProperty(WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    mode, teach_label = "recognize", None
    hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.6)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                logger.error("Camera stopped sending frames")
                break
            frame = fit(cv2.flip(frame, 1))
            result = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

            prediction_label, confidence = None, 0.0
            hand = result.multi_hand_landmarks[0] if result.multi_hand_landmarks else None
            if hand is not None:
                mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                vec = landmarks_to_vector([(p.x, p.y, p.z) for p in hand.landmark])
                if mode == "teach":
                    bank.add(vec, teach_label)
                    if bank.count(teach_label) >= cfg.samples_per_sign:
                        bank.save()
                        speaker.say(teach_label)
                        mode, teach_label = "recognize", None
                elif mode == "recognize":
                    pred = bank.predict(vec)
                    prediction_label, confidence = pred.label, pred.confidence

            if mode == "recognize" and (word := stabilizer.update(prediction_label)):
                speaker.say(word)

            state = PanelState(
                mode=mode, labels=cfg.labels, counts=bank.counts(), word=prediction_label,
                confidence=confidence, teach_label=teach_label,
                teach_progress=bank.count(teach_label) if teach_label else 0,
                teach_target=cfg.samples_per_sign, hand_visible=hand is not None,
            )  # fmt: skip
            cv2.imshow(WINDOW, np.hstack([frame, panel.render(state)]))

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):  # q or Esc
                break
            if key == ord("f"):
                fullscreen = not fullscreen
                cv2.setWindowProperty(
                    WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN if fullscreen else cv2.WINDOW_NORMAL
                )
            elif key == ord("t"):
                mode = "select"
            elif key == ord("s"):
                bank.save()
            elif key == ord("c"):
                bank.clear()
                bank.save()
                stabilizer.reset()
            elif mode == "select" and ord("1") <= key <= ord("9"):
                i = key - ord("1")
                if i < len(cfg.labels):
                    teach_label = cfg.labels[i]
                    bank.remove_label(teach_label)  # re-teach this sign from scratch
                    mode = "teach"
                else:
                    mode = "recognize"
    finally:
        hands.close()
        cap.release()
        cv2.destroyAllWindows()
        speaker.close()
