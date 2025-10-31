import sys
import os
import streamlit as st
import cv2
from PIL import Image
import numpy as np
import pandas as pd
from datetime import datetime
import mediapipe as mp
import torch
import tempfile
# ------------------------------
# Add YOLOv5 to path
# ------------------------------
sys.path.append("datasets/CHV/yolov5")
from models.common import DetectMultiBackend
from utils.general import non_max_suppression, scale_boxes
from utils.plots import Annotator, colors
from utils.torch_utils import select_device

from ultralytics import YOLO
from datasets.CHV.yolov5.utils.augmentations import letterbox

# ------------------------------
# Load Models
# ------------------------------
device = select_device("cpu")

# PPE YOLOv5 model
ppe_model = DetectMultiBackend(
    "datasets/CHV/yolov5/runs/train/ppe_yolov5s2/weights/best.pt",
    device=device
)

# Generic YOLOv8 model
loto_model = YOLO(
    "LOTO_Recognition_v3i_yolov8/runs/detect/loto_detection2/weights/best.pt",
)

# Mediapipe for ergonomics
mp_pose = mp.solutions.pose
pose = mp_pose.Pose()
mp_drawing = mp.solutions.drawing_utils

# ------------------------------
# Streamlit Setup
# ------------------------------
st.set_page_config(page_title="Jessy Manager - Virtual Inspector", layout="wide")
st.title("🕵️ Jessy Manager - The Virtual Inspector")
st.markdown("Upload **image or video** for PPE, LOTO, or ergonomics compliance analysis.")

mode = st.selectbox("Inspection Mode", ["PPE Detection", "LOTO Compliance", "Ergonomic Assessment"])
media_type = st.radio("Choose Media Type", ["Image", "Video"], horizontal=True)

uploaded_file = st.file_uploader("Upload Media", type=["jpg", "jpeg", "png", "mp4", "mov", "avi"])

# ------------------------------
# Detection Functions
# ------------------------------
def run_yolov5(img, conf_thres=0.5, iou_thres=0.45, max_det=100):
    """Run YOLOv5 PPE detection"""
    im = np.array(img)[:, :, ::-1].copy()
    im = letterbox(im, new_shape=640, stride=32, auto=True)[0]

    im_tensor = torch.from_numpy(im).permute(2, 0, 1).float().unsqueeze(0) / 255.0
    im_tensor = im_tensor.to(device)

    with torch.no_grad():
        preds = ppe_model(im_tensor)[0]

    preds = non_max_suppression(preds, conf_thres=conf_thres, iou_thres=iou_thres, max_det=max_det)[0]

    annotated = im.copy()
    annotator = Annotator(annotated, line_width=2)
    dets = []

    if preds is not None and len(preds):
        preds[:, :4] = scale_boxes(im_tensor.shape[2:], preds[:, :4], annotated.shape).round()
        preds = preds[preds[:, 4].argsort(descending=True)]  

        for *xyxy, conf, cls in preds:
            cls = int(cls)
            conf = float(conf)
            coords = [int(x.item()) for x in xyxy]
            label = f"{ppe_model.names[cls]} {conf:.2f}"
            dets.append((ppe_model.names[cls], conf, coords))
            annotator.box_label(xyxy, label, color=colors(cls, True))

    return annotator.result(), dets


def run_yolov8(img):
    """Run YOLOv8"""
    results = loto_model.predict(np.array(img), imgsz=640, conf=0.2)
    annotated = results[0].plot()
    dets = []
    for box in results[0].boxes:
        cls = int(box.cls.cpu().numpy()[0])
        conf = float(box.conf.cpu().numpy()[0])
        xyxy = box.xyxy.cpu().numpy()[0].tolist()
        dets.append((loto_model.names[cls], conf, xyxy))
    return annotated, dets


def run_mediapipe(img):
    """Run Mediapipe for ergonomics"""
    results = pose.process(np.array(img))
    annotated = np.array(img).copy()
    dets = []

    if results.pose_landmarks:
        mp_drawing.draw_landmarks(
            annotated,
            results.pose_landmarks,
            mp_pose.POSE_CONNECTIONS
        )

        landmarks = results.pose_landmarks.landmark
        shoulder, hip, knee = landmarks[11], landmarks[23], landmarks[25]
        back_angle = abs((hip.y - shoulder.y) / (knee.y - hip.y + 1e-6))

        if back_angle > 0.6:
            dets.append(("Bad Posture (Bent)", 0.95, None))
        else:
            dets.append(("Good Posture", 0.95, None))

    return annotated, dets

# ------------------------------
# Helper: Format Detections
# ------------------------------
def format_dets(dets, frame_id):
    formatted = []
    for cls, conf, coords in dets:
        formatted.append({
            "Frame": frame_id,
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Class": cls,
            "Confidence": f"{conf:.2f}",
            "Coordinates": str(coords) if coords else "-"
        })
    return formatted

# ------------------------------
# Main Logic
# ------------------------------
if uploaded_file:
    if media_type == "Image":
        img = Image.open(uploaded_file).convert("RGB")
        st.image(img, caption="Original")

        st.subheader("🧠 AI Detection")

        if mode == "PPE Detection":
            annotated, labels = run_yolov5(img)
        elif mode == "LOTO Compliance":
            annotated, labels = run_yolov8(img)
        elif mode == "Ergonomic Assessment":
            annotated, labels = run_mediapipe(img)

        st.image(annotated, caption="Detections")
        st.write("Detected:", labels)

        detection_log = format_dets(labels, frame_id=1)

        if detection_log:
            st.subheader("📋 Detection Log")
            log_df = pd.DataFrame(detection_log)
            st.dataframe(log_df, use_container_width=True)

            csv = log_df.to_csv(index=False).encode("utf-8")
            st.download_button("📥 Download Log as CSV", csv, "detection_log.csv", "text/csv")

    elif media_type == "Video":
        tfile = tempfile.NamedTemporaryFile(delete=False)
        tfile.write(uploaded_file.read())

        cap = cv2.VideoCapture(tfile.name)
        frame_count = 0
        detection_log = []
        stframe = st.empty()

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame_count += 1
            if frame_count % 5 != 0:
                continue

            img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img_rgb)

            if mode == "PPE Detection":
                annotated, labels = run_yolov5(img_pil)
            elif mode == "LOTO Compliance":
                annotated, labels = run_yolov8(img_pil)
            elif mode == "Ergonomic Assessment":
                annotated, labels = run_mediapipe(img_pil)

            detection_log.extend(format_dets(labels, frame_id=frame_count))
            stframe.image(annotated, caption=f"Frame {frame_count}", channels="RGB")

        cap.release()

        if detection_log:
            st.subheader("📋 Detection Log (Video)")
            log_df = pd.DataFrame(detection_log)
            st.dataframe(log_df, use_container_width=True)

            csv = log_df.to_csv(index=False).encode("utf-8")
            st.download_button("📥 Download Log as CSV", csv, "video_detections.csv", "text/csv")