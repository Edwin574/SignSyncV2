import cv2
from cvzone.HandTrackingModule import HandDetector
from cvzone.ClassificationModule import Classifier  # For translation
import numpy as np
import math
import time
import os
import base64
from flask import Flask, jsonify, request
from flask_cors import CORS

# --- Flask App Initialization ---
app = Flask(__name__)
CORS(app)

# --- Global Configuration & State Variables ---
# Common
cap = None
detector = None
offset = 20
imgSize = 300
main_app_mode = 'translation'  # 'data_collection' or 'translation'
hand_processing_mode = 'single'  # 'single' or 'double', shared by both app modes
last_feed_image_b64 = None  # For general feed display

# Data Collection Specific
dc_folder_name = "Default_Sign"  # Default folder for saving collected data
dc_save_counter = 0
dc_last_imgWhite_for_saving = None  # Stores the imgWhite to be saved

# Translation Specific
classifier = None
labels = []
tr_current_prediction_text = ""
tr_stable_prediction_display = ""
tr_prediction_counter = 0
tr_prediction_stability_threshold = 5
tr_sentence = []
tr_max_sentence_length = 7
tr_last_stable_prediction_time = 0
tr_prediction_add_to_sentence_timeout = 2.0  # seconds

# Paths (determined in initialize_resources)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "Model")
MODEL_PATH = os.path.join(MODEL_DIR, "keras_model.h5")
LABELS_PATH = os.path.join(MODEL_DIR, "labels.txt")
DATA_DIR_BASE = os.path.join(BASE_DIR, "Data")


# --- Utility Functions ---
def encode_image_to_base64(image_np):
    if image_np is None:
        return None
    _, buffer = cv2.imencode('.jpg', image_np)
    return base64.b64encode(buffer).decode('utf-8')


def load_labels_from_file(labels_path_local):
    try:
        with open(labels_path_local, 'r') as file:
            loaded_labels = [line.strip() for line in file if line.strip()]
        print(f"Labels loaded: {loaded_labels}")
        return loaded_labels
    except FileNotFoundError:
        print(f"Error: Labels file not found at {labels_path_local}")
        return []
    except Exception as e:
        print(f"Error reading labels file: {e}")
        return []


def display_text_on_image(img, text_lines, position="bottom_center"):
    # Simplified text display, primarily for bottom center
    h, w, _ = img.shape
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.9
    thickness = 2
    color = (255, 255, 255)  # White text
    bg_color = (0, 0, 0)  # Black background
    padding = 10
    line_spacing = 5  # Extra spacing between lines

    if not isinstance(text_lines, list):
        text_lines = [text_lines]

    total_text_height = 0
    max_text_width = 0
    line_heights_and_baselines = []

    for line in text_lines:
        if not line: continue  # Skip empty lines
        (lw, lh), baseline = cv2.getTextSize(line, font, font_scale, thickness)
        actual_line_height = lh + baseline
        line_heights_and_baselines.append({'text_h': lh, 'baseline': baseline, 'total_h': actual_line_height, 'w': lw})
        total_text_height += actual_line_height + line_spacing
        max_text_width = max(max_text_width, lw)

    if total_text_height > 0:
        total_text_height -= line_spacing  # Remove spacing from last line

    if position == "bottom_center":
        bg_h = total_text_height + 2 * padding
        bg_w = max_text_width + 2 * padding

        bg_x1 = (w - bg_w) // 2
        bg_y1 = h - bg_h - padding  # Margin from bottom
        bg_x2 = bg_x1 + bg_w
        bg_y2 = bg_y1 + bg_h

        # Ensure bounds
        bg_x1 = max(0, bg_x1)
        bg_y1 = max(0, bg_y1)
        bg_x2 = min(w, bg_x2)
        bg_y2 = min(h, bg_y2)

        if bg_y1 < bg_y2 and bg_x1 < bg_x2:  # Valid rectangle
            overlay = img.copy()
            cv2.rectangle(overlay, (bg_x1, bg_y1), (bg_x2, bg_y2), bg_color, -1)
            alpha = 0.6
            cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0, img)

        current_y = bg_y1 + padding
        for i, line in enumerate(text_lines):
            if not line: continue
            line_data = line_heights_and_baselines[i]
            text_x = bg_x1 + padding + (max_text_width - line_data['w']) // 2  # Center each line within max_width
            text_y = current_y + line_data['text_h']  # Y pos is for bottom-left of text
            cv2.putText(img, line, (text_x, text_y), font, font_scale, color, thickness)
            current_y += line_data['total_h'] + line_spacing


# --- Core Hand Processing Logic (Common for both modes up to imgWhite) ---
def get_processed_hand_image(img_full_frame, hand_data_list_or_single, processing_mode, target_img_size, crop_offset):
    """
    Processes one or two hands to create a cropped and squared image on a white background.
    Returns imgCrop (the direct crop) and imgWhite (crop on white square).
    """
    imgWhite = np.ones((target_img_size, target_img_size, 3), np.uint8) * 255
    imgCrop = None

    if processing_mode == 'single' and hand_data_list_or_single:
        hand = hand_data_list_or_single[0]  # Take the first hand
        x, y, w_bbox, h_bbox = hand['bbox']
        imgCrop = img_full_frame[max(0, y - crop_offset):min(img_full_frame.shape[0], y + h_bbox + crop_offset),
                  max(0, x - crop_offset):min(img_full_frame.shape[1], x + w_bbox + crop_offset)]
        effective_h, effective_w = h_bbox, w_bbox

    elif processing_mode == 'double' and len(hand_data_list_or_single) >= 2:
        hands_to_process = hand_data_list_or_single[:2]  # Take the first two hands
        min_x = min(hands_to_process[0]['bbox'][0], hands_to_process[1]['bbox'][0])
        min_y = min(hands_to_process[0]['bbox'][1], hands_to_process[1]['bbox'][1])
        max_x_bbox_end = max(hands_to_process[0]['bbox'][0] + hands_to_process[0]['bbox'][2],
                             hands_to_process[1]['bbox'][0] + hands_to_process[1]['bbox'][2])
        max_y_bbox_end = max(hands_to_process[0]['bbox'][1] + hands_to_process[0]['bbox'][3],
                             hands_to_process[1]['bbox'][1] + hands_to_process[1]['bbox'][3])

        effective_w = max_x_bbox_end - min_x
        effective_h = max_y_bbox_end - min_y

        imgCrop = img_full_frame[max(0, min_y - crop_offset):min(img_full_frame.shape[0], max_y_bbox_end + crop_offset),
                  max(0, min_x - crop_offset):min(img_full_frame.shape[1], max_x_bbox_end + crop_offset)]
    else:  # Not enough hands for the mode or no hands
        return None, None

    if imgCrop is None or imgCrop.size == 0:
        return None, None

    aspectRatio = effective_h / effective_w if effective_w > 0 else 0

    if aspectRatio > 1:  # Height is greater
        k = target_img_size / effective_h
        wCal = math.ceil(k * effective_w)
        if wCal <= 0: return imgCrop, None  # Avoid resize error with zero width
        imgResize = cv2.resize(imgCrop, (wCal, target_img_size))
        wGap = math.ceil((target_img_size - wCal) / 2)
        imgWhite[:, max(0, wGap):min(target_img_size, wCal + wGap)] = imgResize[:, :min(target_img_size - wGap, wCal)]
    elif aspectRatio <= 1 and aspectRatio > 0:  # Width is greater or equal
        k = target_img_size / effective_w
        hCal = math.ceil(k * effective_h)
        if hCal <= 0: return imgCrop, None  # Avoid resize error with zero height
        imgResize = cv2.resize(imgCrop, (target_img_size, hCal))
        hGap = math.ceil((target_img_size - hCal) / 2)
        imgWhite[max(0, hGap):min(target_img_size, hCal + hGap), :] = imgResize[:min(target_img_size - hGap, hCal), :]
    else:  # if aspectRatio is 0 (e.g. w or h is 0 from bbox)
        # Could place the crop in the center of imgWhite or return as is
        # For now, let's just return if aspect ratio is problematic
        return imgCrop, None

    return imgCrop, imgWhite


# --- Initialization Function ---
def initialize_resources():
    global cap, detector, classifier, labels, BASE_DIR, MODEL_DIR, MODEL_PATH, LABELS_PATH, DATA_DIR_BASE

    print("--- Initializing Application Resources ---")
    print(f"Base directory: {BASE_DIR}")
    print(f"Model directory: {MODEL_DIR}")
    print(f"Data directory base: {DATA_DIR_BASE}")

    # Initialize Camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("FATAL: Could not open video stream.")
        return False
    print("Camera initialized successfully.")

    # Initialize Hand Detector
    detector = HandDetector(maxHands=2)  # Common for both modes
    print("Hand detector initialized.")

    # Initialize Data Collection Directory
    os.makedirs(DATA_DIR_BASE, exist_ok=True)
    print(f"Base data directory '{DATA_DIR_BASE}' ensured.")

    # Initialize Translation Mode Resources (Classifier and Labels)
    print(f"Attempting to load model from: {MODEL_PATH}")
    print(f"Attempting to load labels from: {LABELS_PATH}")
    if os.path.exists(MODEL_PATH) and os.path.exists(LABELS_PATH):
        labels = load_labels_from_file(LABELS_PATH)
        if labels:
            try:
                classifier = Classifier(MODEL_PATH, LABELS_PATH)  # cvzone Classifier needs labels_path
                print("Classifier initialized successfully.")
            except Exception as e:
                print(f"ERROR: Could not initialize Classifier: {e}")
                classifier = None  # Ensure it's None if init fails
        else:
            print("ERROR: Labels file loaded empty. Classifier not initialized.")
            classifier = None
    else:
        print("WARNING: Model or labels file not found. Translation mode will be non-functional.")
        classifier = None
        labels = []

    print("--- Resources Initialization Complete ---")
    return True


# --- API Endpoints ---
@app.route('/status', methods=['GET'])
def get_app_status():
    return jsonify({
        "message": "Application backend is running.",
        "app_mode": main_app_mode,
        "hand_processing_mode": hand_processing_mode,
        "camera_ready": cap.isOpened() if cap else False,
        "model_loaded_for_translation": classifier is not None,
        "labels_loaded_for_translation": len(labels) > 0,
        "data_collection_folder": os.path.join(DATA_DIR_BASE,
                                               dc_folder_name) if main_app_mode == 'data_collection' else None,
        "data_collection_counter": dc_save_counter if main_app_mode == 'data_collection' else None,
        "translation_sentence": " ".join(tr_sentence) if main_app_mode == 'translation' else None,
    })


@app.route('/switch_app_mode', methods=['POST'])
def switch_app_mode_api():
    global main_app_mode
    data = request.get_json()
    new_mode = data.get('mode')
    if new_mode in ['data_collection', 'translation']:
        main_app_mode = new_mode
        # Reset mode-specific states if necessary
        if main_app_mode == 'data_collection':
            global dc_last_imgWhite_for_saving
            dc_last_imgWhite_for_saving = None  # Clear pending save
        elif main_app_mode == 'translation':
            global tr_sentence, tr_current_prediction_text, tr_prediction_counter, tr_stable_prediction_display
            tr_sentence = []
            tr_current_prediction_text = ""
            tr_prediction_counter = 0
            tr_stable_prediction_display = ""
        print(f"Switched app mode to: {main_app_mode}")
        return jsonify({"status": "success", "new_app_mode": main_app_mode})
    return jsonify({"error": "Invalid app mode specified"}), 400


@app.route('/switch_hand_mode', methods=['POST'])
def switch_hand_mode_api():
    global hand_processing_mode
    data = request.get_json()
    new_hand_mode = data.get('hand_mode')
    if new_hand_mode in ['single', 'double']:
        hand_processing_mode = new_hand_mode
        print(f"Switched hand processing mode to: {hand_processing_mode}")
        return jsonify({"status": "success", "new_hand_mode": hand_processing_mode})
    return jsonify({"error": "Invalid hand processing mode"}), 400


# --- Data Collection Endpoints ---
@app.route('/dc/set_save_folder', methods=['POST'])
def dc_set_save_folder():
    global dc_folder_name, dc_save_counter, DATA_DIR_BASE
    if main_app_mode != 'data_collection':
        return jsonify({"error": "Not in data collection mode"}), 403

    data = request.get_json()
    new_folder = data.get('folder_name')
    if new_folder and isinstance(new_folder, str) and new_folder.strip():
        dc_folder_name = new_folder.strip().replace(" ", "_")  # Sanitize
        # Reset counter if folder changes
        dc_save_counter = 0
        # Ensure directory exists
        os.makedirs(os.path.join(DATA_DIR_BASE, dc_folder_name), exist_ok=True)
        print(f"Data collection folder set to: {dc_folder_name}")
        return jsonify({"status": "success", "current_folder": dc_folder_name})
    return jsonify({"error": "Invalid folder name"}), 400


@app.route('/dc/process_and_preview', methods=['GET'])
def dc_process_and_preview():
    global dc_last_imgWhite_for_saving, last_feed_image_b64
    if main_app_mode != 'data_collection':
        return jsonify({"error": "Not in data collection mode"}), 403
    if not cap or not cap.isOpened() or not detector:
        return jsonify({"error": "Camera or detector not ready"}), 503

    success, img = cap.read()
    if not success:
        return jsonify({"error": "Failed to capture frame"}), 500

    img_for_detection = img.copy()
    hands, img_with_hands_drawn = detector.findHands(img_for_detection, draw=True)

    img_crop_preview, img_white_preview = None, None
    detection_info = "No hands detected or not enough for current mode."

    if hands:
        if (hand_processing_mode == 'single' and len(hands) > 0) or \
                (hand_processing_mode == 'double' and len(hands) >= 2):
            img_crop_preview, img_white_preview = get_processed_hand_image(img, hands, hand_processing_mode, imgSize,
                                                                           offset)
            if img_white_preview is not None:
                dc_last_imgWhite_for_saving = img_white_preview.copy()  # Store for saving
                detection_info = f"{hand_processing_mode.capitalize()} hand(s) processed."
            else:
                dc_last_imgWhite_for_saving = None
                detection_info = f"{hand_processing_mode.capitalize()} hand(s) detected but processing failed."
    else:
        dc_last_imgWhite_for_saving = None

    # Add info to feed image
    display_text_on_image(img_with_hands_drawn, [f"Mode: DC - {hand_processing_mode}", f"Folder: {dc_folder_name}",
                                                 f"Saved: {dc_save_counter}"])
    last_feed_image_b64 = encode_image_to_base64(img_with_hands_drawn)

    return jsonify({
        "status": "success",
        "detection_info": detection_info,
        "feed_image_base64": last_feed_image_b64,
        "processed_image_base64": encode_image_to_base64(dc_last_imgWhite_for_saving)  # Send the one stored for saving
    })


@app.route('/dc/save_processed_image', methods=['POST'])
def dc_save_image():
    global dc_save_counter, DATA_DIR_BASE, dc_folder_name
    if main_app_mode != 'data_collection':
        return jsonify({"error": "Not in data collection mode"}), 403
    if dc_last_imgWhite_for_saving is None:
        return jsonify({"error": "No processed image available to save"}), 400

    current_save_folder = os.path.join(DATA_DIR_BASE, dc_folder_name)
    os.makedirs(current_save_folder, exist_ok=True)  # Ensure it exists

    dc_save_counter += 1
    filepath = os.path.join(current_save_folder, f'Image_{time.time()}_{dc_save_counter}.jpg')
    try:
        cv2.imwrite(filepath, dc_last_imgWhite_for_saving)
        print(f"Saved image to {filepath}")
        return jsonify({"status": "saved", "filepath": filepath, "counter": dc_save_counter})
    except Exception as e:
        print(f"Error saving image: {e}")
        return jsonify({"error": f"Failed to save image: {str(e)}"}), 500


# --- Translation Endpoints ---
@app.route('/tr/predict', methods=['GET'])
def tr_predict_gesture():
    global tr_current_prediction_text, tr_prediction_counter, tr_sentence, tr_stable_prediction_display
    global tr_last_stable_prediction_time, last_feed_image_b64

    if main_app_mode != 'translation':
        return jsonify({"error": "Not in translation mode"}), 403
    if not cap or not cap.isOpened() or not detector:
        return jsonify({"error": "Camera or detector not ready"}), 503
    if not classifier or not labels:
        return jsonify({"error": "Classifier or labels not loaded for translation"}), 503

    success, img = cap.read()
    if not success: return jsonify({"error": "Failed to capture frame"}), 500

    img_for_detection = img.copy()
    hands, img_with_hands_drawn = detector.findHands(img_for_detection, draw=True)

    raw_prediction_this_frame = ""
    # processed_hand_img_debug = None # The imgWhite from processing

    if hands:
        if (hand_processing_mode == 'single' and len(hands) > 0) or \
                (hand_processing_mode == 'double' and len(hands) >= 2):
            _, img_white_for_prediction = get_processed_hand_image(img, hands, hand_processing_mode, imgSize, offset)
            # processed_hand_img_debug = img_white_for_prediction # For potential debug display
            if img_white_for_prediction is not None:
                try:
                    prediction_scores, index = classifier.getPrediction(img_white_for_prediction, draw=False)
                    if 0 <= index < len(labels):
                        raw_prediction_this_frame = labels[index]
                except Exception as e:
                    print(f"Classifier prediction error: {e}")

    # --- Prediction Stability & Sentence Logic ---
    if raw_prediction_this_frame and raw_prediction_this_frame == tr_current_prediction_text:
        tr_prediction_counter += 1
    elif raw_prediction_this_frame:  # Prediction changed
        tr_current_prediction_text = raw_prediction_this_frame
        tr_prediction_counter = 1
        tr_stable_prediction_display = f"({tr_current_prediction_text})"
    else:  # No hand or no prediction
        # Maintain current text for a bit if hands disappear briefly, or clear
        # For now, let's clear if no prediction
        if not tr_current_prediction_text:  # Only clear if already empty
            tr_stable_prediction_display = ""
        tr_current_prediction_text = ""  # Always clear raw if no new one
        tr_prediction_counter = 0

    current_time_seconds = time.time()
    if tr_prediction_counter >= tr_prediction_stability_threshold:
        tr_stable_prediction_display = tr_current_prediction_text  # Show as stable

        can_add_to_sentence = (len(tr_sentence) == 0 or tr_current_prediction_text != tr_sentence[-1])
        if can_add_to_sentence and tr_current_prediction_text:  # Ensure it's not empty
            time_since_last_add = current_time_seconds - tr_last_stable_prediction_time
            if time_since_last_add > tr_prediction_add_to_sentence_timeout or len(tr_sentence) == 0:
                if len(tr_sentence) >= tr_max_sentence_length:
                    tr_sentence.pop(0)
                tr_sentence.append(tr_current_prediction_text)
                tr_last_stable_prediction_time = current_time_seconds
                tr_prediction_counter = 0  # Reset to avoid immediate re-add

    # --- Display Text on Image ---
    display_lines = [f"Mode: TR - {hand_processing_mode}"]
    sentence_str = " ".join(tr_sentence)
    if sentence_str:
        display_lines.append(f"Sentence: {sentence_str}")
    if tr_stable_prediction_display and (
    not sentence_str or tr_stable_prediction_display != tr_sentence[-1] if tr_sentence else True):
        display_lines.append(f"Current: {tr_stable_prediction_display}")

    display_text_on_image(img_with_hands_drawn, display_lines)
    last_feed_image_b64 = encode_image_to_base64(img_with_hands_drawn)

    return jsonify({
        "status": "success",
        "feed_image_base64": last_feed_image_b64,
        "raw_prediction": raw_prediction_this_frame,
        "stable_display_prediction": tr_stable_prediction_display,
        "current_sentence": sentence_str
        # "processed_hand_image_base64": encode_image_to_base64(processed_hand_img_debug) # Optional debug
    })


@app.route('/tr/clear_sentence', methods=['POST'])
def tr_clear_sentence_api():
    global tr_sentence, tr_current_prediction_text, tr_prediction_counter, tr_stable_prediction_display, tr_last_stable_prediction_time
    if main_app_mode != 'translation': return jsonify({"error": "Not in translation mode"}), 403
    tr_sentence = []
    # Optionally reset current prediction state too, or let it continue detecting
    # tr_current_prediction_text = ""
    # tr_prediction_counter = 0
    # tr_stable_prediction_display = ""
    tr_last_stable_prediction_time = time.time()  # Reset timer
    print("Translation sentence cleared.")
    return jsonify({"status": "success", "message": "Sentence cleared", "current_sentence": ""})


@app.route('/tr/force_add_word', methods=['POST'])
def tr_force_add_word_api():
    global tr_sentence, tr_current_prediction_text, tr_prediction_counter, tr_last_stable_prediction_time
    if main_app_mode != 'translation': return jsonify({"error": "Not in translation mode"}), 403

    if tr_current_prediction_text and tr_prediction_counter >= tr_prediction_stability_threshold:
        if len(tr_sentence) == 0 or tr_current_prediction_text != tr_sentence[-1]:
            if len(tr_sentence) >= tr_max_sentence_length:
                tr_sentence.pop(0)
            tr_sentence.append(tr_current_prediction_text)
            tr_last_stable_prediction_time = time.time()
            tr_prediction_counter = 0  # Reset to avoid immediate re-add
            msg = f"Word '{tr_current_prediction_text}' forced into sentence."
            print(msg)
            return jsonify({"status": "success", "message": msg, "current_sentence": " ".join(tr_sentence)})
        else:
            return jsonify({"status": "info", "message": "Word already last in sentence."}), 200
    else:
        return jsonify({"status": "failed", "message": "No stable prediction to add."}), 400


# --- Main Execution ---
if __name__ == '__main__':
    if initialize_resources():
        print("\nFlask app starting on http://0.0.0.0:5000")
        print("  App Mode Endpoints:")
        print("    - GET  /status")
        print("    - POST /switch_app_mode  (payload: {'mode': 'data_collection' | 'translation'})")
        print("    - POST /switch_hand_mode (payload: {'hand_mode': 'single' | 'double'})")
        print("  Data Collection Endpoints (when app_mode is 'data_collection'):")
        print("    - POST /dc/set_save_folder (payload: {'folder_name': 'YourSignName'})")
        print("    - GET  /dc/process_and_preview")
        print("    - POST /dc/save_processed_image")
        print("  Translation Endpoints (when app_mode is 'translation'):")
        print("    - GET  /tr/predict")
        print("    - POST /tr/clear_sentence")
        print("    - POST /tr/force_add_word\n")
        app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
    else:
        print("Failed to initialize critical resources. Flask app will not start.")

    if cap and cap.isOpened():
        cap.release()
    cv2.destroyAllWindows()