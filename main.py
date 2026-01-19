import cv2
import face_recognition
import pickle
import pandas as pd
from datetime import datetime
from tkinter import *
from tkinter import ttk, messagebox, simpledialog
from PIL import Image, ImageTk
import os
import winsound
import time

# ================= CONFIG =================
DISTANCE_THRESHOLD = 0.45
ADMIN_PASSWORD = "puttan@7880"
UNKNOWN_SAVE_COOLDOWN = 10  # seconds

# ================= PATHS =================
UNKNOWN_DIR = "unknown_faces"
CSV_FILE = "attendance.csv"
EXCEL_FILE = "attendance.xlsx"
MONTHLY_REPORT = "monthly_report.xlsx"
ENCODINGS_FILE = "encodings.pkl"

os.makedirs(UNKNOWN_DIR, exist_ok=True)

# ================= LOAD ENCODINGS =================
if not os.path.exists(ENCODINGS_FILE):
    messagebox.showerror("Error", "encodings.pkl not found")
    exit()

with open(ENCODINGS_FILE, "rb") as f:
    data = pickle.load(f)

known_encodings = list(data.values())
known_names = [os.path.splitext(n)[0] for n in data.keys()]

# ================= ATTENDANCE DATA =================
if os.path.exists(CSV_FILE):
    df = pd.read_csv(CSV_FILE)
else:
    df = pd.DataFrame(columns=["Name", "Date", "Time"])
    df.to_csv(CSV_FILE, index=False)

today = datetime.now().strftime("%Y-%m-%d")
marked_today = set(df[df["Date"] == today]["Name"].tolist())

last_unknown_time = 0

# ================= FUNCTIONS =================
def beep(freq, dur):
    winsound.Beep(freq, dur)

def mark_attendance(name):
    global df, marked_today

    if name in marked_today:
        beep(700, 200)
        return "already"

    now = datetime.now()
    df = pd.concat([df, pd.DataFrame([[name, today, now.strftime("%H:%M:%S")]],
                     columns=df.columns)])

    df.to_csv(CSV_FILE, index=False)
    df.to_excel(EXCEL_FILE, index=False)

    marked_today.add(name)
    update_attendance()
    beep(1000, 300)
    return "marked"

def save_unknown_face(frame):
    global last_unknown_time
    if time.time() - last_unknown_time < UNKNOWN_SAVE_COOLDOWN:
        return
    filename = f"{UNKNOWN_DIR}/unknown_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    cv2.imwrite(filename, frame)
    beep(400, 600)
    last_unknown_time = time.time()

def reset_attendance():
    pwd = simpledialog.askstring("Admin", "Enter Admin Password", show="*")
    if pwd != ADMIN_PASSWORD:
        messagebox.showerror("Error", "Wrong Password")
        return

    global df, marked_today
    df = pd.DataFrame(columns=["Name", "Date", "Time"])
    df.to_csv(CSV_FILE, index=False)
    df.to_excel(EXCEL_FILE, index=False)
    marked_today.clear()
    update_attendance()
    messagebox.showinfo("Success", "Attendance Reset Successful")

def generate_monthly_report():
    if df.empty:
        messagebox.showwarning("No Data", "No attendance data found")
        return

    df["Month"] = pd.to_datetime(df["Date"]).dt.to_period("M")
    report = df.groupby(["Month", "Name"]).size().reset_index(name="Days Present")
    report.to_excel(MONTHLY_REPORT, index=False)
    messagebox.showinfo("Report Generated", f"{MONTHLY_REPORT} created")

# ================= UI =================
root = Tk()
root.title("Face Recognition Attendance System")
root.geometry("1200x680")
root.configure(bg="#f4f6f9")

# Header
header = Frame(root, bg="#1f2933", height=60)
header.pack(fill=X)

Label(header, text="Face Recognition Attendance Dashboard",
      bg="#1f2933", fg="white",
      font=("Segoe UI", 18, "bold")).pack(side=LEFT, padx=20)

Button(header, text="Reset", command=reset_attendance,
       bg="#dc2626", fg="white").pack(side=RIGHT, padx=10)

Button(header, text="Monthly Report", command=generate_monthly_report,
       bg="#2563eb", fg="white").pack(side=RIGHT, padx=10)

status_label = Label(root, text="", font=("Segoe UI", 11, "bold"),
                     bg="#f4f6f9")
status_label.pack(pady=5)

content = Frame(root, bg="#f4f6f9")
content.pack(fill=BOTH, expand=True, padx=15, pady=15)

# Camera
camera_card = Frame(content, bg="white")
camera_card.pack(side=LEFT, fill=BOTH, expand=True, padx=10)

lmain = Label(camera_card, bg="black")
lmain.pack(padx=10, pady=10)

# Attendance Table
attendance_card = Frame(content, bg="white")
attendance_card.pack(side=RIGHT, fill=BOTH, expand=True, padx=10)

columns = ("Name", "Date", "Time")
tree = ttk.Treeview(attendance_card, columns=columns, show="headings")
for c in columns:
    tree.heading(c, text=c)
    tree.column(c, anchor=CENTER)

tree.pack(fill=BOTH, expand=True, padx=10, pady=10)

def update_attendance():
    tree.delete(*tree.get_children())
    for _, r in df.iterrows():
        tree.insert("", END, values=(r["Name"], r["Date"], r["Time"]))

update_attendance()

# ================= CAMERA =================
cap = cv2.VideoCapture(0)

def show_frame():
    ret, frame = cap.read()
    if not ret:
        return

    small = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

    locations = face_recognition.face_locations(rgb)
    encodings = face_recognition.face_encodings(rgb, locations)

    for enc, loc in zip(encodings, locations):
        distances = face_recognition.face_distance(known_encodings, enc)
        name = "Unknown"
        alert = "Unknown Person"
        color = (0, 0, 255)

        if len(distances) > 0:
            best = distances.argmin()
            if distances[best] < DISTANCE_THRESHOLD:
                name = known_names[best]
                res = mark_attendance(name)
                alert = "Marked ✔" if res == "marked" else "Already Marked ⚠"
                color = (0, 180, 0) if res == "marked" else (0, 165, 255)
            else:
                save_unknown_face(frame)

        top, right, bottom, left = [v * 4 for v in loc]
        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
        cv2.putText(frame, name, (left, top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
        cv2.putText(frame, alert, (left, bottom + 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    img = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA)))
    lmain.imgtk = img
    lmain.configure(image=img)
    lmain.after(15, show_frame)

show_frame()
root.mainloop()
cap.release()
cv2.destroyAllWindows()
