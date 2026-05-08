import face_recognition
import cv2
import numpy as np
from time import sleep
import os
import sys
import datetime
import pandas as pd
import smtplib
from email.message import EmailMessage
import imghdr

# Email Setup
email_add = 'dhanapriya988@gmail.com'
email_pass = "said uvzg xujf gflc"
msg = EmailMessage()
msg['Subject'] = "Unauthorized"
msg['From'] = email_add
msg['To'] = "nikkitha1808@gmail.com"
msg.set_content("Unauthorized access detected")

# Email sending function
def email():
    with open('capture.jpg','rb') as f:
        file_data = f.read()
        file_type = imghdr.what(f.name)
        file_name = f.name
    msg.add_attachment(file_data, maintype='image', subtype=file_type, filename=file_name)
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(email_add, email_pass)
        smtp.send_message(msg)

# Banking operations menu
def run_banking_operations(user_name):
    print(f"\nWelcome, {user_name}! Banking operations started.")
    balance = 10000  # Initial balance for demo

    while True:
        print("\nChoose an operation:")
        print("1. Deposit")
        print("2. Withdraw")
        print("3. Check Balance")
        print("4. Exit")
        choice = input("Enter your choice (1/2/3/4): ")

        if choice == '1':
            deposit_amount = float(input("Enter amount to deposit: ₹"))
            balance += deposit_amount
            print(f"₹{deposit_amount} deposited. New Balance: ₹{balance}")
        elif choice == '2':
            withdraw_amount = float(input("Enter amount to withdraw: ₹"))
            if withdraw_amount <= balance:
                balance -= withdraw_amount
                print(f"₹{withdraw_amount} withdrawn. New Balance: ₹{balance}")
            else:
                print("Withdraw failed: Insufficient balance.")
        elif choice == '3':
            print(f"Current Balance: ₹{balance}")
        elif choice == '4':
            print("Exiting banking operations.")
            break
        else:
            print("Invalid choice. Please try again.")

# Face recognition setup
video_capture = cv2.VideoCapture(0)
print("Library Imported Successfully")

# Known face setup
Nikkitha_image = face_recognition.load_image_file("nikitha.jpg")
Nikkitha_face_encoding = face_recognition.face_encodings(Nikkitha_image)[0]

known_face_encodings = [Nikkitha_face_encoding]
known_face_names = ["Nikkitha"]

face_locations = []
face_encodings = []
face_names = []
process_this_frame = True
banking_started = False  # Flag to run banking operations only once

while True:
    ret, frame = video_capture.read(0)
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
            best_match_index = np.argmin(face_distances)
            if matches[best_match_index]:
                name = known_face_names[best_match_index]
            face_names.append(name)

    process_this_frame = not process_this_frame

    for (top, right, bottom, left), name in zip(face_locations, face_names):
        top *= 4
        right *= 4
        bottom *= 4
        left *= 4

        cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
        cv2.rectangle(frame, (left, bottom - 35), (right, bottom), (0, 0, 255), cv2.FILLED)
        font = cv2.FONT_HERSHEY_DUPLEX
        cv2.putText(frame, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)
        cv2.imwrite("capture.jpg", frame)

        if name == "Nikkitha" and not banking_started:
            print("Nikkitha recognized.")
            banking_started = True
            run_banking_operations(name)
        
        elif name == "Unknown":
            print("Unknown face detected!")
            
    cv2.imshow('Video', cv2.resize(frame, (800, 600)))
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

video_capture.release()
cv2.destroyAllWindows()

