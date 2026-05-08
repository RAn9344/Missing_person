import face_recognition
import cv2
import numpy as np
import smtplib
from email.message import EmailMessage
import imghdr
import serial
import time
import threading

# ---------------- CONFIG ----------------
EMAIL_ADDR = 'galwintechofficial@gmail.com'
EMAIL_PASS = "tozk rptg ieel nyar"
EMAIL_TO = "anugracyp@gmail.com"
GSM_PORT = 'COM18'
PHONE_NUMBER = "+919344099940"
UNKNOWN_ALERT_COOLDOWN = 60  # seconds between unknown alerts


# ---------------- EMAIL ALERT ----------------
def email_alert(image_path='capture.jpg'):
    try:
        msg = EmailMessage()
        msg['Subject'] = "Unauthorized Access Detected"
        msg['From'] = EMAIL_ADDR
        msg['To'] = EMAIL_TO
        msg.set_content("⚠️ Unauthorized person detected in the banking system.")

        with open(image_path, 'rb') as f:
            file_data = f.read()
            file_type = imghdr.what(f.name)
            file_name = f.name
        msg.add_attachment(file_data, maintype='image', subtype=file_type, filename=file_name)

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(EMAIL_ADDR, EMAIL_PASS)
            smtp.send_message(msg)
        print("✅ Email sent successfully.")
    except Exception as e:
        print("❌ Email error:", e)


# ---------------- GSM ALERT ----------------
def gsm_alert():
    try:
        gsm = serial.Serial(port=GSM_PORT, baudrate=9600, timeout=2)
        time.sleep(2)

        def send_at(cmd, delay=1):
            gsm.write((cmd + '\r').encode())
            time.sleep(delay)
            resp = gsm.read_all().decode(errors='ignore')
            print(f"\n>>> {cmd}\n{resp}")
            return resp

        print("🔌 Initializing GSM module...")

        send_at("AT")
        send_at("ATE0")
        send_at("AT+CMGF=1")  # SMS Text mode
        send_at("AT+CSQ")     # Signal strength
        send_at("AT+CREG?")
        send_at("AT+FCLASS=0")  # Voice mode

        # Wait until network registered
        for _ in range(10):
            resp = send_at("AT+CREG?")
            if "+CREG: 0,1" in resp or "+CREG: 0,5" in resp:
                print("✅ Network Registered!")
                break
            print("⏳ Waiting for network...")
            time.sleep(3)
        else:
            print("❌ Network not found. Exiting GSM alert.")
            gsm.close()
            return

        def send_sms(number, text):
            print(f"\n📨 Sending SMS to {number} ...")
            send_at('AT+CSCS="GSM"')  # Set character set
            send_at("AT+CMGF=1")       # SMS Text mode
            gsm.write(('AT+CMGS="' + number + '"\r').encode())
            time.sleep(1)
            gsm.write((text + "\x1A").encode())  # Ctrl+Z
            time.sleep(5)  # give module enough time to send
            resp = gsm.read_all().decode(errors='ignore')
            print(resp)
            if "OK" in resp or "+CMGS:" in resp:
                print("✅ SMS Sent Successfully!")
            else:
                print("❌ SMS may have failed. Check SIM balance or text mode support.")

        def make_call(number, duration=10):
            print(f"\n📞 Calling {number} ...")
            resp = send_at(f"ATD{number};", 2)
            if "OK" in resp or "CONNECT" in resp:
                print("📞 Call initiated successfully.")
                time.sleep(duration)
                send_at("ATH")
                print("📴 Call Ended.")
            else:
                print("⚠️ Call command failed. Check SIM call capability or voice mode.")

        message = "⚠️ Unauthorized access detected in the banking system!"
        send_sms(PHONE_NUMBER, message)
        time.sleep(3)
        make_call(PHONE_NUMBER, duration=8)

        gsm.close()
        print("✅ GSM Alert completed successfully.")

    except Exception as e:
        print("❌ GSM Error:", e)


# ---------------- BANKING MENU (runs in thread) ----------------
def run_banking_operations(user_name):
    try:
        print(f"\nWelcome, {user_name}! Banking operations started in thread {threading.current_thread().name}.")
        balance = 10000  # demo balance
        while True:
            print("\nChoose an operation:")
            print("1. Deposit")
            print("2. Withdraw")
            print("3. Check Balance")
            print("4. Exit banking menu")
            choice = input("Enter your choice (1/2/3/4): ")

            if choice == '1':
                try:
                    deposit_amount = float(input("Enter amount to deposit: ₹"))
                    balance += deposit_amount
                    print(f"₹{deposit_amount} deposited. New Balance: ₹{balance}")
                except:
                    print("Invalid amount.")
            elif choice == '2':
                try:
                    withdraw_amount = float(input("Enter amount to withdraw: ₹"))
                    if withdraw_amount <= balance:
                        balance -= withdraw_amount
                        print(f"₹{withdraw_amount} withdrawn. New Balance: ₹{balance}")
                    else:
                        print("Withdraw failed: Insufficient balance.")
                except:
                    print("Invalid amount.")
            elif choice == '3':
                print(f"Current Balance: ₹{balance}")
            elif choice == '4':
                print("Exiting banking operations.")
                break
            else:
                print("Invalid choice. Please try again.")
    except Exception as e:
        print("Banking thread error:", e)


# ---------------- FACE RECOGNITION SETUP ----------------
video_capture = cv2.VideoCapture(0)
if not video_capture.isOpened():
    print("❌ Error: Unable to access camera. Trying alternate indices...")
    for idx in (1, 2, 3):
        video_capture = cv2.VideoCapture(idx)
        if video_capture.isOpened():
            print(f"✅ Camera opened at index {idx}")
            break
    else:
        raise SystemExit("No camera available. Exiting.")

print("✅ Library Imported Successfully and camera opened.")

# Load known faces
nandhini_image = face_recognition.load_image_file("nandhini.jpeg")
nandhini_face_encoding = face_recognition.face_encodings(nandhini_image)[0]

renu_image = face_recognition.load_image_file("renu.jpeg")
renu_face_encoding = face_recognition.face_encodings(renu_image)[0]

surnina_image = face_recognition.load_image_file("s.jpeg")
surnina_face_encoding = face_recognition.face_encodings(surnina_image)[0]

known_face_encodings = [nandhini_face_encoding, renu_face_encoding, surnina_face_encoding]
known_face_names = ["nandhini", "renu", "surnina"]

face_locations, face_encodings, face_names = [], [], []
process_this_frame = True

# Thread and alert control
banking_thread = None
banking_lock = threading.Lock()
last_unknown_alert_time = 0
alert_lock = threading.Lock()


def start_banking_thread(user_name):
    global banking_thread
    with banking_lock:
        if banking_thread is None or not banking_thread.is_alive():
            banking_thread = threading.Thread(target=run_banking_operations, args=(user_name,),
                                              daemon=True, name=f"Banking-{user_name}")
            banking_thread.start()
            print(f"🔁 Started banking thread for {user_name}.")
        else:
            print("🔒 Banking already in progress in another thread.")
            run_banking_operations(user_name)



def start_alerts_thread(image_path='capture.jpg'):
    global last_unknown_alert_time
    with alert_lock:
        now = time.time()
        if now - last_unknown_alert_time < UNKNOWN_ALERT_COOLDOWN:
            print("⏳ Alert cooldown active, skipping alert.")
            return
        last_unknown_alert_time = now

    def alerts():
        try:
            print("🚨 Running alerts (email + GSM) in background thread.")
            email_alert(image_path)
            gsm_alert()
        except Exception as e:
            print("Alert thread error:", e)

    threading.Thread(target=alerts, daemon=True, name="AlertThread").start()


# ---------------- MAIN LOOP ----------------
try:
    while True:
        ret, frame = video_capture.read()
        if not ret or frame is None:
            print("⚠️ Frame not received, skipping iteration.")
            time.sleep(0.1)
            continue

        small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb_small_frame = small_frame[:, :, ::-1]

        if process_this_frame:
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
            face_names = []
            for face_encoding in face_encodings:
                matches = face_recognition.compare_faces(known_face_encodings, face_encoding)
                name = "Unknown"
                face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
                if len(face_distances) > 0:
                    best_match_index = np.argmin(face_distances)
                    if matches[best_match_index]:
                        name = known_face_names[best_match_index]
                face_names.append(name)

        process_this_frame = not process_this_frame

        for (top, right, bottom, left), name in zip(face_locations, face_names):
            top *= 4; right *= 4; bottom *= 4; left *= 4
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
            cv2.rectangle(frame, (left, bottom - 35), (right, bottom), (0, 0, 255), cv2.FILLED)
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(frame, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)
            cv2.imwrite("capture.jpg", frame)

            if name in known_face_names:
                print(f"✅ {name} recognized.")
                start_banking_thread(name)
            elif name == "Unknown":
                print("⚠️ Unknown face detected!")
                start_alerts_thread("capture.jpg")

        cv2.imshow('Video', cv2.resize(frame, (800, 600)))
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("🔚 Exiting main loop.")
            break

except KeyboardInterrupt:
    print("🔚 Interrupted by user.")

finally:
    video_capture.release()
    cv2.destroyAllWindows()
    print("🧹 Cleanup done. Program exiting.")
