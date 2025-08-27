import cv2 #4.11.0.86
import mediapipe as mp #0.10.21
import pyautogui  #0.9.54
import win32gui #YOK
import time # YOK
import threading #YOK
import speech_recognition as sr #3.14.3

#PYTHON VERSION 3.9

# Mediapipe
mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands

# Kamera
cap = cv2.VideoCapture(0)
cap.set(3, 1280)
cap.set(4, 720)

# Zaman ve durum değişkenleri
last_action_time = 0
action_delay = 1.0
last_voice_command_time = 0
voice_command_delay = 5.0
last_command = ""
is_playing = True
current_song = "Sarki Bilgisi Bekleniyor"
voice_command_result = ""
is_listening = False
listen_start_time = 0
listen_duration = 5
listening_mode = False
mic_blink_state = True
last_blink_time = time.time()

# Renk döngüsü
color = [255, 0, 0]
direction = [0, 1, 0]

# Ses tanıma
recognizer = sr.Recognizer()
mic = sr.Microphone()

# Mikrofon ikon görüntüsü
def draw_microphone_icon(frame):
    global mic_blink_state, last_blink_time
    h, w, _ = frame.shape
    center_x = w - 30
    center_y = 30

    # Blink efekti
    if listening_mode and time.time() - last_blink_time > 0.5:
        mic_blink_state = not mic_blink_state
        last_blink_time = time.time()

    color = (0, 255, 0) if mic_blink_state else (0, 0, 255)
    cv2.circle(frame, (center_x, center_y), 10, color, -1)
    cv2.rectangle(frame, (center_x - 3, center_y + 10), (center_x + 3, center_y + 25), color, -1)
    cv2.ellipse(frame, (center_x, center_y + 30), (8, 4), 0, 0, 180, color, -1)
    return frame

# Şeffaf şarkı kutusu çizimi
def draw_background_box(frame, current_song, color):
    text = f"Sarki: {current_song}"
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.7
    thickness = 2

    # Şarkı Yazı boyutunu alma
    (text_width, text_height), _ = cv2.getTextSize(text, font, font_scale, thickness)

    # Kutunun sağ alt köşesi, metin uzunluğuna göre ayarlanır
    x1, y1 = 5, 5
    x2, y2 = x1 + text_width + 20, y1 + text_height + 20  # ekstra boşluk

    # Arka plan gölgelik kutucuk
    overlay = frame.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), (0, 0, 0), -1)
    frame = cv2.addWeighted(overlay, 0.4, frame, 0.6, 0)

    # Yazıyı yazdırma
    cv2.putText(frame, text, (x1 + 10, y1 + text_height + 5), font, font_scale, tuple(color), thickness)
    return frame


# Renk döngüsü güncelle
def update_color(color, direction):
    for i in range(3):
        color[i] += direction[i] * 13
        if color[i] >= 255:
            color[i] = 255
            direction[i] = -1
        elif color[i] <= 0:
            color[i] = 0
            direction[i] = 0
            next_index = (i + 1) % 3
            direction[next_index] = 1
    return color, direction

# Spotify'ın pencere başlığından şarkıyı alma
def get_spotify_song_title():
    def enum_window_callback(hwnd, result):
        title = win32gui.GetWindowText(hwnd)
        if "Spotify" in title or "-" in title:
            result.append(title)
    result = []
    win32gui.EnumWindows(enum_window_callback, result)
    return result[0] if result else "Sarki bulunamadi"

# Sesli komutu dinleme
def listen_command():
    global voice_command_result, last_voice_command_time, is_listening
    try:
        with mic as source:
            print("Dinleme başladı...")
            recognizer.adjust_for_ambient_noise(source)
            audio = recognizer.listen(source, timeout=listen_duration, phrase_time_limit=listen_duration)
        command = recognizer.recognize_google(audio, language="tr-TR").lower()
        voice_command_result = command
        last_voice_command_time = time.time()
        print(f"Algilanan komut: {command}")
    except:
        voice_command_result = ""
    finally:
        is_listening = False

# Kutuya tıklama ile sesli komutu dinlemeyi başlatma
def mouse_callback(event, x, y, flags, param):
    global listening_mode
    if event == cv2.EVENT_LBUTTONDOWN:
        if 5 <= x <= 325 and 5 <= y <= 45:
            listening_mode = not listening_mode

cv2.namedWindow("Camera")
cv2.setMouseCallback("Camera", mouse_callback)

# Mediapipe ile el takibi
with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7) as hands:
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)

        lm_list = []
        x_index, y_index = 0, 0

        if result.multi_hand_landmarks:
            for hand_landmarks in result.multi_hand_landmarks:
                for id, lm in enumerate(hand_landmarks.landmark):
                    lm_x, lm_y = int(lm.x * w), int(lm.y * h)
                    lm_list.append((lm_x, lm_y))
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            if lm_list:
                x_index = lm_list[8][0]
                y_index = lm_list[8][1]
                current_time = time.time()

                if x_index > w * 0.75 and (current_time - last_action_time) > action_delay:
                    pyautogui.press('nexttrack')
                    last_command = "Sarki ileri (El)"
                    last_action_time = current_time

                elif x_index < w * 0.25 and (current_time - last_action_time) > action_delay:
                    pyautogui.press('prevtrack')
                    last_command = "Sarki geri (El)"
                    last_action_time = current_time

                elif y_index < h * 0.3 and (current_time - last_action_time) > action_delay:
                    pyautogui.press('volumeup')
                    last_command = "Ses arttirildi (El)"
                    last_action_time = current_time

                elif y_index > h * 0.7 and (current_time - last_action_time) > action_delay:
                    pyautogui.press('volumedown')
                    last_command = "Ses azaltildi (El)"
                    last_action_time = current_time

                elif all(lm_list[i][1] > lm_list[i - 2][1] for i in [8, 12, 16, 20]) and (
                        current_time - last_action_time) > action_delay:
                    pyautogui.press('playpause')
                    is_playing = not is_playing
                    last_command = "Durdur/Devam (El)"
                    last_action_time = current_time

        if time.time() - last_action_time > 1.0:
            current_song = get_spotify_song_title()

        # Sesli komut kutucuğu
        box_x1, box_y1 = int(w * 0.7), int(h * 0.1)
        box_x2, box_y2 = int(w * 0.85), int(h * 0.25)
        cv2.rectangle(frame, (box_x1, box_y1), (box_x2, box_y2), (0, 255, 0), 2)

        if (box_x1 < x_index < box_x2) and (box_y1 < y_index < box_y2) and not is_listening:
            is_listening = True
            listen_start_time = time.time()
            threading.Thread(target=listen_command, daemon=True).start()

        if is_listening:
            elapsed = time.time() - listen_start_time
            if elapsed < listen_duration:
                cv2.putText(frame, f"Dinliyor... {int(listen_duration - elapsed)}s", (box_x1, box_y2 + 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        if voice_command_result and (time.time() - last_voice_command_time) < 1.5 and not is_listening:
            cmd = voice_command_result
            voice_command_result = ""

            if "ilerle" in cmd or "next" in cmd:
                pyautogui.press('nexttrack')
                last_command = f"Sarki ileri (Ses)"
            elif "geri" in cmd or "prev" in cmd:
                pyautogui.press('prevtrack')
                last_command = f"Sarki geri (Ses)"
            elif "devam" in cmd or "play" in cmd:
                pyautogui.press('playpause')
                is_playing = True
                last_command = f"Oynat (Ses)"
            elif "dur" in cmd or "pause" in cmd:
                pyautogui.press('playpause')
                is_playing = False
                last_command = f"Durdur (Ses)"
            elif "ses aç" in cmd or "yüksel" in cmd:
                pyautogui.press('volumeup')
                last_command = f"Ses arttirildi (Ses)"
            elif "ses kıs" in cmd or "düşür" in cmd:
                pyautogui.press('volumedown')
                last_command = f"Ses azaltildi (Ses)"
            else:
                last_command = f"Bilinmeyen komut: {cmd}"
            last_action_time = time.time()

        # Arayüzdeki kutucuklar yazı ve çizimler
        color, direction = update_color(color, direction)
        frame = draw_background_box(frame, current_song, color)
        frame = draw_microphone_icon(frame)

        cv2.putText(frame, f"Komut: {last_command}", (10, h - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.putText(frame, f"SES AZALT", (600, 630),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 3)
        cv2.putText(frame, f"SES ARTTIR", (600, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 3)
        cv2.putText(frame, f"SARKIYI GERI AL", (70, 350),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 3)
        cv2.putText(frame, f"SARKIYI GEC", (1050, 350),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 3)

        cv2.putText(frame, "Sesli Komutlar Listesi:", (10, h - 200), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
        cv2.putText(frame, "'ilerle' / 'next' -> Sarki gecme", (10, h - 180), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        cv2.putText(frame, "'geri' / 'prev'  -> Sarki geri alma", (10, h - 160), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        cv2.putText(frame, "'devam' / 'play' -> Oynat", (10, h - 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        cv2.putText(frame, "'dur' / 'pause'  -> Durdur", (10, h - 120), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        cv2.putText(frame, "'ses ac / yuksel' -> Ses +", (10, h - 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        cv2.putText(frame, "'ses kis / dusur' -> Ses -", (10, h - 80), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        cv2.imshow("Camera", frame)
        if cv2.waitKey(1) & 0xFF == 27:  # ESC ile kapat
            break

cap.release()
cv2.destroyAllWindows()
