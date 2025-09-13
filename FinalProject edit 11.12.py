# ---------------------- ระบบพื้นฐาน ----------------------
import os
import shutil
import re
import hashlib
import sqlite3
from datetime import datetime, timedelta

# ---------------------- Tkinter และ UI ----------------------
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry

# ---------------------- รูปภาพและกราฟ ----------------------
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ---------------------- PDF และรายงาน ----------------------
import webbrowser
from reportlab.pdfgen import canvas as report_canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

#---------- ตอกบัตรทำงานวันที่ 28/04/2025 เวลา 20:43 น. ----------
#-------- ล่าสุดของงวันนี้ วันนี้คคือวันที่ 22/04/2025 ทำล่าสสุดนะอันนี้คืออันล่าสุดของวันนี้นะ
#-----------------------------------แก้การแก้ไขข้มลแล้วให้เวลาแก้ไขให้แสดงันที่
#-----------------------------------แก้ไขกตรงadminให้มีมีแสดงผู้ฝากสัตว์เลี้ยงแล้ว

#-----------------------------------แก้ไขการ ปฎิทินใหนการเลือกฝากสัตว์เลี้ยง



# เชื่อมต่อฐานข้อมูล SQLite
conn = sqlite3.connect("C:\\projectCode\pet_hotel.db")
cursor = conn.cursor()


# ตรวจสอบว่ามีคอลัมน์ payment_status ในตาราง pets หรือไม่
try:
    cursor.execute('''ALTER TABLE pets ADD COLUMN payment_status TEXT DEFAULT 'pending' ''')
    conn.commit()
except sqlite3.OperationalError:
    pass  # คอลัมน์มีอยู่แล้ว

try:
    cursor.execute("ALTER TABLE pets ADD COLUMN slip_path TEXT")
    conn.commit()
except sqlite3.OperationalError:
    pass

# สร้างตาราง customers สำหรับเก็บข้อมูลลูกค้า
cursor.execute('''
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT NOT NULL,
    phone TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    role1 TEXT DEFAULT 'user'
)
''')

#ตารางห้อง
cursor.execute('''
CREATE TABLE IF NOT EXISTS rooms (
    room_id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_name TEXT NOT NULL,
    room_type TEXT NOT NULL, -- ประเภทห้อง S, M, L
    max_capacity INTEGER DEFAULT 1, -- แต่ละห้องรับได้เพียง 1 ตัว
    current_occupancy INTEGER DEFAULT 0
)
''')
cursor.execute("""
    DELETE FROM rooms 
    WHERE rowid NOT IN (
        SELECT MIN(rowid) 
        FROM rooms 
        GROUP BY room_name
    )
""")
conn.commit()
room_types = ["S", "M", "L"]
for room_type in room_types:
    for i in range(1, 13):
        room_name = f"{room_type}{i}"
        cursor.execute("SELECT COUNT(*) FROM rooms WHERE room_name = ?", (room_name,))
        count = cursor.fetchone()[0]
        if count == 0:
            cursor.execute("INSERT INTO rooms (room_name, room_type) VALUES (?, ?)", (room_name, room_type))

conn.commit()



#ตาราง pets สำหรับเก็บข้อมูลสัตว์เลี้ยง
cursor.execute('''
CREATE TABLE IF NOT EXISTS pets (
    pet_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER,
    pet_name TEXT NOT NULL,
    pet_type TEXT NOT NULL,
    pet_breed TEXT NOT NULL,
    pet_weight REAL NOT NULL,
    service_type TEXT NOT NULL,
    service_cost REAL NOT NULL,
    date TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
)
''')
try:
    cursor.execute("ALTER TABLE pets ADD COLUMN room_id INTEGER DEFAULT NULL")
except sqlite3.OperationalError:
    pass

try:
    cursor.execute("ALTER TABLE pets ADD COLUMN start_date TEXT")
except sqlite3.OperationalError:
    pass

try:
    cursor.execute("ALTER TABLE pets ADD COLUMN end_date TEXT")
except sqlite3.OperationalError:
    pass # ถ้ามี column นี้อยู่แล้วให้ข้ามไป
#ตาราง bills สำหรับการเก็บบิลการฝากสัตว์เลี้ยง

cursor.execute('''
CREATE TABLE IF NOT EXISTS bills (
    bill_id INTEGER PRIMARY KEY AUTOINCREMENT,  
    customer_id INTEGER,
    total_cost REAL NOT NULL,
    date TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
)
''')

# ตาราง bill_items สำหรับเก็บรายการสัตว์เลี้ยงในแต่ละบิล
cursor.execute('''
CREATE TABLE IF NOT EXISTS bill_items (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bill_id INTEGER,
    pet_id INTEGER,
    service_cost REAL NOT NULL,
    FOREIGN KEY (bill_id) REFERENCES bills (bill_id),
    FOREIGN KEY (pet_id) REFERENCES pets (pet_id)
)
''')
# ตารางจำนวนห้อง
cursor.execute('''
CREATE TABLE IF NOT EXISTS rooms (
    room_id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_name TEXT NOT NULL,
    room_type TEXT NOT NULL,
    max_capacity INTEGER DEFAULT 1,  --  กำหนด max_capacity เป็น 1
    current_occupancy INTEGER DEFAULT 0
)
''')
cursor.execute("DELETE FROM customers WHERE username = 'admin1'")
conn.commit()

hashed_data = hashlib.sha256(b"admin123").hexdigest()


#---------------------------------------------- ฟังก์ชันสำหรับการสมัครสมาชิก----------------------------------------


def create_admin_account():
    admin_username = "admin1"
    admin_password = hashlib.sha256("admin123".encode()).hexdigest()
    try:
        cursor.execute(
            "INSERT INTO customers (name, address, phone, username, password, role1) VALUES (?, ?, ?, ?, ?, ?)",
            ("Administrator", "Admin Address", "0000000000", admin_username, admin_password, "admin")
        )
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # Admin account already exists
create_admin_account()


def validate_input(username, password, name, address, phone):
    """ฟังก์ชันตรวจสอบข้อมูล Username, Password, Name, Address และ Phone"""
    if not username or not password or not name or not address or not phone:
        messagebox.showerror("Error", "กรุณากรอกข้อมูลให้ครบถ้วน")
        return False
    
    # ตรวจสอบความยาวของ Username
    if not (6<= len(username) <= 20):
        messagebox.showerror("Error", "Username ต้องมีความยาวระหว่าง 6 ถึง 20 ตัวอักษร")
        return False
    
    # ตรวจสอบความยาวของ Password
    if not (6 <= len(password) <= 20):
        messagebox.showerror("Error", "Password ต้องมีความยาวระหว่าง 6 ถึง 20 ตัวอักษร")
        return False
    
    # ตรวจสอบ Username ให้อนุญาตเฉพาะตัวอักษรอังกฤษหรือตัวเลข 
    if not username.isalnum() and not re.match(r'^[A-Za-z0-9ก-๙]+$', username):  # เพิ่มการตรวจสอบตัวอักษรไทย
        messagebox.showerror("Error", "Username ต้องมีเฉพาะตัวอักษรอังกฤษ, ตัวเลข หรือ ตัวอักษรไทย")
        return False
    
    # ตรวจสอบ Password ให้มีตัวอักษรและตัวเลขอย่างน้อยหนึ่งตัว
    if not re.match(r'^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\dก-๙]{6,20}$', password):  # เพิ่มตัวอักษรไทยใน Password
        messagebox.showerror("Error", "Password ต้องมีตัวอักษรและตัวเลขอย่างน้อยหนึ่งตัว")
        return False
    
    # ตรวจสอบเบอร์โทร
    if not (len(phone) == 10 and phone.isdigit()):
        messagebox.showerror("Error", "Phone ต้องมีความยาว 10 ตัวเลขเท่านั้น")
        return False
    
    # ตรวจสอบความยาวของชื่อ
    if not (1 <= len(name) <= 50):
        messagebox.showerror("Error", "Name ต้องมีความยาวระหว่าง 1 ถึง 50 ตัวอักษร")
        return False
    
    # ตรวจสอบความยาวของที่อยู่
    if not (1 <= len(address) <= 200):
        messagebox.showerror("Error", "Address ต้องมีความยาวระหว่าง 1 ถึง 200 ตัวอักษร")
        return False
    return True
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# ฟังก์ชันสำหรับการสมัครสมาชิก
def register_user():
    """บันทึกข้อมูลผู้ใช้ใหม่ลงฐานข้อมูล"""
    name = entry_name.get()
    address = entry_address.get()
    phone = entry_phone.get()
    username = entry_register_username.get()
    password = entry_register_password.get()
    confirm_password = entry_confirm_password.get()

    if password != confirm_password:
        messagebox.showerror("Error", "รหัสผ่านและการยืนยันรหัสผ่านไม่ตรงกัน")
        return

    if validate_input(username, password, name, address, phone):
        try:
            cursor.execute("INSERT INTO customers (name, address, phone, username, password, role1) VALUES (?, ?, ?, ?, ?, ?)",
                           (name, address, phone, username, hash_password(password), "user"))
            conn.commit()
            messagebox.showinfo("Success", "สมัครสมาชิกสำเร็จแล้ว")
            register_window.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "ชื่อผู้ใช้นี้ถูกใช้แล้ว")

def register():
    """เปิดหน้าต่างสมัครสมาชิก"""
    global register_window, entry_name, entry_address, entry_phone
    global entry_register_username, entry_register_password, entry_confirm_password
    global bg_image

    register_window = tk.Toplevel()
    register_window.title("Register")
    register_window.geometry("600x540+500+150")

    # โหลดภาพพื้นหลัง
    bg_image = Image.open(r"C:\projectCode\register_new.png")
    bg_image = bg_image.resize((600, 540), Image.Resampling.LANCZOS)
    bg_image = ImageTk.PhotoImage(bg_image)

    canvas = tk.Canvas(register_window, width=600, height=540)
    canvas.pack(fill="both", expand=True)
    canvas.create_image(0, 0, image=bg_image, anchor="nw")

    # สร้าง Label และ Entry
    
    entry_name = tk.Entry(register_window, font=("Arial", 12))
    entry_name.place(x=240, y=120, width=300, height=25)

    
    entry_address = tk.Entry(register_window, font=("Arial", 12))
    entry_address.place(x=240, y=180, width=300, height=25)

   
    entry_phone = tk.Entry(register_window, font=("Arial", 12))
    entry_phone.place(x=240, y=245, width=300, height=25)

    
    entry_register_username = tk.Entry(register_window, font=("Arial", 12))
    entry_register_username.place(x=240, y=305, width=300, height=25)

    
    entry_register_password = tk.Entry(register_window, font=("Arial", 12))
    entry_register_password.place(x=240, y=365, width=300, height=25)

    
    entry_confirm_password = tk.Entry(register_window, show="*", font=("Arial", 12))
    entry_confirm_password.place(x=240, y=425, width=300, height=25)

    # ปุ่ม Register
    btn_register = tk.Button(register_window, text="Register", command=register_user, bg="#4CAF50", fg="white", font=("Arial", 12))
    btn_register.place(x=230, y=475, width=150, height=30)

    register_window.mainloop()




#---------------------หน้าหลักหลังจากลอ็อคอิน-------------------------

def main_menu(user, conn):
    root = tk.Tk()
    root.title("หน้าหลัก - ระบบโรงแรมรับฝากสัตว์เลี้ยง")
    root.geometry("1920x1080")

    # โหลดรูปภาพพื้นหลัง
    image = Image.open(r"C:\projectCode\price_pet_new\main_manu_price_01.png")
    resized_image = image.resize((1520, 780))
    background_image = ImageTk.PhotoImage(resized_image)

    canvas = tk.Canvas(root, width=1920, height=1080)
    canvas.pack(fill="both", expand=True)
    canvas.create_image(0, 0, image=background_image, anchor="nw")

    # กรอบข้อมูลผู้ใช้
    user_info_frame = tk.Frame(canvas, bg="#5CD0E1")
    canvas.create_window(300, 240, window=user_info_frame)

    user_info_labels = {}

    user_info_labels['name'] = tk.Label(user_info_frame, text=f"ชื่อ: {user[1]}", font=("Helvetica", 24), bg="#5CD0E1", fg="gray11")
    user_info_labels['name'].pack(anchor="w")

    user_info_labels['address'] = tk.Label(user_info_frame, text=f"ที่อยู่: {user[2][:22]}", font=("Helvetica", 24), bg="#5CD0E1", fg="gray11")
    user_info_labels['address'].pack(anchor="w")

    user_info_labels['phone'] = tk.Label(user_info_frame, text=f"เบอร์โทร: {user[3]}", font=("Helvetica", 24), bg="#5CD0E1", fg="gray11")
    user_info_labels['phone'].pack(anchor="w")

    # กรอบปุ่ม
    button_frame = tk.Frame(canvas, bg="#5CD0E1")
    canvas.create_window(310, 500, window=button_frame)

    button_width = 25  

    tk.Button(button_frame, text="ฝากสัตว์เลี้ยง", command=lambda: add_pet(user),
              bg="#4CAF50", fg="white", font=("Helvetica", 20), height=2, width=button_width).pack(fill="x", pady=5)

    tk.Button(button_frame, text="ดูประวัติการฝากสัตว์เลี้ยง", command=lambda: view_deposit_history(user),
              bg="#03A9F4", fg="white", font=("Helvetica", 20), height=2, width=button_width).pack(fill="x", pady=5)

    tk.Button(button_frame, text="ชำระเงิน", command=lambda: payment_dashboard(user),
              bg="#FF9800", fg="white", font=("Helvetica", 20), height=2, width=button_width).pack(fill="x", pady=5)

    tk.Button(button_frame, text="แก้ไขข้อมูลส่วนตัว", 
              command=lambda: edit_user_info(user, conn, user_info_labels),
              bg="#FFC107", fg="white", font=("Helvetica", 18), height=2, width=button_width).pack(fill="x", pady=5)




 #------------------------ def show_about_us ---------------------------------------------------

    def show_about_us():
        
        about_window = tk.Toplevel(root)
        about_window.title("About Us")
        about_window.geometry("600x400+800+200")
        about_window.configure(bg="#5CD0E1")

        # ใส่รูปในหน้าต่างใหม่                                                                                                                                                                                                                                                                                                                                                                                                                    
        about_image = Image.open(r"C:\projectCode\about us.png")  # ใส่ไฟล์รูปภาพที่คุณต้องการ
        resized_about_image = about_image.resize((600, 400))  # ปรับขนาดรูปภาพ
        about_photo = ImageTk.PhotoImage(resized_about_image)

        # แสดงรูปในหน้าต่าง
        label = tk.Label(about_window, image=about_photo)
        label.image = about_photo  # เก็บ reference ของรูปไว้
        label.pack(pady=20)

    # สร้างปุ่มสำหรับ About Us
    about_us_image = Image.open(r"C:\projectCode\about us.png")  # ไฟล์ภาพสำหรับปุ่ม
    resized_about_us = about_us_image.resize((50, 50))  # ปรับขนาดรูปปุ่ม
    about_us_photo = ImageTk.PhotoImage(resized_about_us)

    # ปุ่ม About Us
    about_us_button = tk.Button(canvas, image=about_us_photo, command=show_about_us,
                                 bg="white", borderwidth=0)
    canvas.create_window(1500, 750, window=about_us_button)  # ตำแหน่งปุ่มในเมนูหลัก

    root.mainloop()


#--------------------------------------------------------------------ฟังก์ชั่นเพิ่มข้อมูลสัตว์เลี้ยง-------------------------------------------------------

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()
def validate_phone(phone):
    return re.match(r"^\d{10}$", phone) is not None
def validate_text_input(text):
    return text.strip() != ""

from tkcalendar import DateEntry
from datetime import date
min_date = date.today()
def add_pet(user):
    def save_pet():
        try:
            pet_name = entry_pet_name.get()
            pet_type = entry_pet_type.get()
            pet_breed = entry_pet_breed.get()
            pet_weight = float(entry_pet_weight.get())
            start_date = entry_date_start.get_date()
            end_date = entry_date_end.get_date()

            if end_date < start_date:
                messagebox.showerror("Error", "วันที่สิ้นสุดต้องไม่น้อยกว่าวันที่เริ่มฝาก")
                return

            duration = (end_date - start_date).days + 1  # รวมวันเริ่มและวันสิ้นสุด        


            # ค้นหาห้องที่มีที่ว่าง
            cursor.execute("""
                SELECT room_id FROM rooms 
                WHERE current_occupancy < max_capacity 
                ORDER BY room_id ASC LIMIT 1
            """)
            room_result = cursor.fetchone()

            if not room_result: 
                messagebox.showerror("Error", "ไม่มีห้องว่างสำหรับสัตว์เลี้ยง")
                return

            room_id = room_result[0]

            # ตรวจสอบข้อมูล
            if not all([pet_type, pet_breed, pet_name, pet_weight, duration, room_id]):
                messagebox.showerror("Error", "กรุณากรอกข้อมูลให้ครบถ้วน")
                return

            if pet_weight <= 0:
                messagebox.showerror("Error", "น้ำหนักสัตว์เลี้ยงต้องมากกว่า 0")
                return
            
            if pet_weight > 1500:
                messagebox.showerror("Error", "น้ำหนักสัตว์เลี้ยงต้องไม่เกิน 1500 กิโลกรัม")
                return
            
            if duration <= 0:
                messagebox.showerror("Error", "จำนวนวันต้องมากกว่า 0")
                return

            if not (re.match(r'^[A-Za-zก-๙\s]+$', pet_type) and 
                    re.match(r'^[A-Za-zก-๙\s]+$', pet_name) and 
                    re.match(r'^[A-Za-zก-๙\s]+$', pet_breed)):
                messagebox.showerror("Error", "ประเภทสัตว์, ชื่อสัตว์ และพันธุ์สัตว์ต้องเป็นตัวอักษรเท่านั้น (อังกฤษหรือไทย) และสามารถมีช่องว่างได้")
                return False

            # คำนวณค่าบริการ
            service_cost = calculate_price(pet_weight, duration)

            # วันที่ปัจจุบัน
            date = datetime.combine(start_date, datetime.now().time()).strftime("%Y-%m-%d %H:%M:%S")

            # บันทึกข้อมูลลงฐานข้อมูล (เหลือไว้เพียงชุดเดียว)
            cursor.execute("""
                INSERT INTO pets (
                    customer_id, pet_name, pet_type, pet_breed,
                    pet_weight, service_type, service_cost,
                    date, room_id, start_date, end_date
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user[0], pet_name, pet_type, pet_breed,
                pet_weight, "รายวัน", service_cost,
                date, room_id, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')
            ))
            
            # อัปเดตจำนวนสัตว์ในห้อง
            cursor.execute("""
                UPDATE rooms SET current_occupancy = current_occupancy + 1 WHERE room_id =?
            """, (room_id,))
            conn.commit()
            messagebox.showinfo("Success", f"เพิ่มข้อมูลการฝากสัตว์เลี้ยงสำเร็จ! ห้องที่ได้รับ: {room_id}\nค่าบริการ: {service_cost:,.0f} บาท")
            add_pet_window.destroy()
            
        except ValueError:
            messagebox.showerror("Error", "กรุณากรอกข้อมูลให้ครบถ้วนและถูกต้อง")
        except sqlite3.Error as e:
            messagebox.showerror("Error", f"เกิดข้อผิดพลาดในการบันทึกข้อมูล: {e}")

    

    # ฟังก์ชันคำนวณค่าบริการ
    def calculate_price(weight, duration):
        if weight < 5:
            return 500 * duration
        elif weight <= 10:
            return 600 * duration
        else:
            return 700 * duration

    # สร้างหน้าต่างใหม่สำหรับเพิ่มข้อมูลสัตว์เลี้ยง
    add_pet_window = tk.Toplevel()
    add_pet_window.title("เพิ่มข้อมูลการฝากสัตว์เลี้ยง")
    add_pet_window.geometry("1920x1080")
    

    # สร้างกรอบหลัก แบ่งหน้าจอเป็น 2 ส่วน (ซ้าย: ฟอร์ม, ขวา: รูปภาพ)
    main_frame = tk.Frame(add_pet_window)
    main_frame.pack(fill="both", expand=True)
    

    # สร้างเฟรมฝั่งซ้ายสำหรับฟอร์ม
    form_frame = tk.Frame(main_frame, padx=20, pady=20, bg="#f2f2f2", width=800)
    form_frame.pack(side="left", fill="y")
    form_frame.configure(bg="#3366CC") 

    # เพิ่มฟอร์มในฝั่งซ้าย
    tk.Label(form_frame, text="ประเภทสัตว์:", font=("Helvetica", 12), bg="#f2f2f2").grid(row=0, column=0, padx=10, pady=5, sticky="e")
    entry_pet_type = tk.Entry(form_frame, font=("Helvetica", 12), width=25)
    entry_pet_type.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(form_frame, text="พันธุ์สัตว์:", font=("Helvetica", 12), bg="#f2f2f2").grid(row=1, column=0, padx=10, pady=5, sticky="e")
    entry_pet_breed = tk.Entry(form_frame, font=("Helvetica", 12), width=25)
    entry_pet_breed.grid(row=1, column=1, padx=10, pady=5)

    tk.Label(form_frame, text="ชื่อสัตว์:", font=("Helvetica", 12), bg="#f2f2f2").grid(row=2, column=0, padx=10, pady=5, sticky="e")
    entry_pet_name = tk.Entry(form_frame, font=("Helvetica", 12), width=25)
    entry_pet_name.grid(row=2, column=1, padx=10, pady=5)

    tk.Label(form_frame, text="น้ำหนักสัตว์ (kg):", font=("Helvetica", 12), bg="#f2f2f2").grid(row=3, column=0, padx=10, pady=5, sticky="e")
    entry_pet_weight = tk.Entry(form_frame, font=("Helvetica", 12), width=25)
    entry_pet_weight.grid(row=3, column=1, padx=10, pady=5)

    # วันที่เริ่มฝาก
    tk.Label(form_frame, text="วันที่เริ่มฝาก:", font=("Helvetica", 12), bg="#f2f2f2").grid(row=4, column=0, padx=10, pady=5, sticky="e")
    entry_date_start = DateEntry(form_frame, font=("Helvetica", 12), width=22, background='darkblue', 
                                foreground='white', date_pattern='yyyy-mm-dd', mindate=min_date)
    entry_date_start.grid(row=4, column=1, padx=10, pady=5, sticky="w")

    # ฟังก์ชันอัปเดตวันที่เริ่ม → ล็อกวันที่สิ้นสุด
    def update_end_date_limit(event):
        selected_start_date = entry_date_start.get_date()
        entry_date_end.config(mindate=selected_start_date)

    entry_date_start.bind("<<DateEntrySelected>>", update_end_date_limit)

    # วันที่สิ้นสุด
    tk.Label(form_frame, text="วันที่สิ้นสุด:", font=("Helvetica", 12), bg="#f2f2f2").grid(row=5, column=0, padx=10, pady=5, sticky="e")
    entry_date_end = DateEntry(form_frame, font=("Helvetica", 12), width=22, background='darkblue',
                            foreground='white', date_pattern='yyyy-mm-dd', mindate=min_date)
    entry_date_end.grid(row=5, column=1, padx=10, pady=5, sticky="w")



    tk.Button(form_frame, text="บันทึก", bg="#33CC33", fg="white", font=("Helvetica", 14), command=save_pet).grid(row=6, column=0, columnspan=2, pady=20)
    

    # สร้างเฟรมฝั่งขวาสำหรับแสดงรูปภาพ
    image_frame = tk.Frame(main_frame, bg="#ffffff")
    image_frame.pack(side="right", fill="both", expand=True)
    image_frame.configure(bg="#3366CC") 

    # แสดงรูปภาพในฝั่งขวา
    image = Image.open("C:\projectCode\price_pet_new\price_show.png")  # ใส่ Path ของรูปภาพ
    resized_image = image.resize((1200, 800))  # ปรับขนาดรูป
    photo = ImageTk.PhotoImage(resized_image)
    image_label = tk.Label(image_frame, image=photo, bg="#ffffff")
    image_label.image = photo  # เก็บ reference เพื่อป้องกัน garbage collection
    image_label.pack(expand=True)


#---------------------------- ฟังก์ชั่นการชำระเงิน -------------------------------


# ฟอนต์ภาษาไทย
font_path = os.path.abspath("c:\WINDOWS\Fonts\THSARABUN.TTF")  # กำหนดพาธของไฟล์ฟอนต์
pdfmetrics.registerFont(TTFont('THSarabun', font_path))  # ลงทะเบียนฟอนต์



def generate_receipt(user, selected_pets, total_cost):
    from reportlab.pdfgen import canvas as report_canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from tkinter import messagebox
    import os, webbrowser
    from datetime import datetime

    # ลงทะเบียนฟอนต์ภาษาไทย
    font_path = os.path.abspath("C:/WINDOWS/Fonts/THSARABUN.TTF")
    pdfmetrics.registerFont(TTFont("THSarabun", font_path))

    # DEBUG: ดูค่าที่เข้ามา
    print("DEBUG user >>>", user)
    print("DEBUG selected_pets >>>", selected_pets)
    print("DEBUG total_cost >>>", total_cost)

    # สร้างไฟล์ PDF
    file_name = f"receipt_{user[0]}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
    pdf_path = os.path.join(os.getcwd(), file_name)

    c = report_canvas.Canvas(pdf_path, pagesize=A4)
    PAGE_WIDTH, PAGE_HEIGHT = A4

    # ชื่อร้าน
    shop_name = "ร้านพักสัตว์เลี้ยง HappyPet"
    receipt_title = "ใบเสร็จการชำระเงิน"
    c.setFont("THSarabun", 28)
    text_width = pdfmetrics.stringWidth(shop_name, "THSarabun", 28)
    c.drawString((PAGE_WIDTH - text_width) / 2, 800, shop_name)

    # หัวข้อใบเสร็จ
    c.setFont("THSarabun", 22)
    title_width = pdfmetrics.stringWidth(receipt_title, "THSarabun", 22)
    c.drawString((PAGE_WIDTH - title_width) / 2, 775, receipt_title)

    # ข้อมูลลูกค้า
    c.setFont("THSarabun", 16)
    c.drawString(50, 740, "ชื่อผู้ใช้: " + str(user[1]))
    c.drawString(350, 740, "วันที่ทำรายการ: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    # ตารางหัวข้อ
    c.setFont("THSarabun", 16)
    c.drawString(50, 710, "รายละเอียดการชำระเงิน:")
    y_position = 690

    headers = ["ชื่อสัตว์", "ประเภท", "เริ่มฝาก", "สิ้นสุด", "จำนวนวัน", "ค่าบริการ"]
    x_positions = [50, 150, 250, 340, 430, 510]
    for i, header in enumerate(headers):
        c.drawString(x_positions[i], y_position, header)
    y_position -= 20

    # รายการสัตว์เลี้ยง
    for pet in selected_pets:
        pet_name = str(pet[1])
        pet_type = str(pet[2])
        start_date = str(pet[5])
        end_date = str(pet[6])

        try:
            d1 = datetime.strptime(start_date, "%Y-%m-%d")
            d2 = datetime.strptime(end_date, "%Y-%m-%d")
            num_days = (d2 - d1).days + 1
        except:
            num_days = "-"

        # ถ้าใกล้สุดหน้ากระดาษ → ขึ้นหน้าใหม่
        if y_position < 100:
            c.showPage()
            c.setFont("THSarabun", 16)
            y_position = 750
            for i, header in enumerate(headers):
                c.drawString(x_positions[i], y_position, header)
            y_position -= 20

        c.setFont("THSarabun", 14)
        values = [pet_name, pet_type, start_date, end_date, str(num_days), f"{float(pet[4]):,.2f} บาท"]
        for i, val in enumerate(values):
            c.drawString(x_positions[i], y_position, str(val))  # ✅ บังคับเป็น string
        y_position -= 18

    # รวมยอด
    c.setFont("THSarabun", 16)
    c.drawString(50, y_position - 30, "ยอดรวมทั้งสิ้น: " + str(f"{float(total_cost):,.2f}") + " บาท")

    # หมายเหตุ
    c.setFont("THSarabun", 14)
    c.drawString(50, y_position - 60, "หมายเหตุ: หากไม่มาฝากในวันที่กำหนด ทางร้านขอสงวนสิทธิ์คืนค่าบริการเพียง 50%")
    c.drawString(50, y_position - 80, "กรุณาเก็บใบเสร็จนี้ไว้เป็นหลักฐานการชำระเงิน")

    # บันทึกและเปิด PDF
    c.save()
    messagebox.showinfo("Success", f"ใบเสร็จถูกบันทึกแล้ว: {pdf_path}")
    webbrowser.open(f"file://{pdf_path}")




def payment_dashboard(user):
    selected_pets = []  # ลิสต์สำหรับเก็บรายการที่เลือก

    def update_total():
        """อัปเดตยอดรวมใน UI"""
        total_cost = sum(float(pet[4]) for pet in selected_pets)
        total_label.config(text=f"ยอดรวม: {total_cost:,.2f} บาท")

    def update_treeview(tree, data):
        """อัปเดต Treeview ด้วยข้อมูลใหม่"""
        for item in tree.get_children():
            tree.delete(item)  # ลบรายการเก่าทั้งหมด
        for row in data:
            tree.insert("", "end", values=row)

    def load_unpaid_pets():
        cursor.execute("""
            SELECT pet_id, pet_name, pet_type, pet_breed, service_cost, start_date, end_date
            FROM pets
            WHERE customer_id = ? AND payment_status != 'paid'
        """, (user[0],))
        return cursor.fetchall()

    def add_to_selected():
        """เพิ่มรายการไปยัง 'รายการที่เลือก'"""
        selected_items = unpaid_tree.selection()
        if not selected_items:
            messagebox.showerror("Error", "กรุณาเลือกรายการที่ต้องการเพิ่ม")
            return

        for item in selected_items:
            pet_data = unpaid_tree.item(item, "values")
            if pet_data not in selected_pets:
                selected_pets.append(pet_data)

        # อัปเดต Treeview และยอดรวม
        update_treeview(selected_tree, selected_pets)
        update_total()

    def remove_from_selected():
        """ลบรายการออกจาก 'รายการที่เลือก'"""
        selected_items = selected_tree.selection()
        if not selected_items:
            messagebox.showerror("Error", "กรุณาเลือกรายการที่ต้องการลบ")
            return

        for item in selected_items:
            pet_data = selected_tree.item(item, "values")
            selected_pets.remove(pet_data)

        # อัปเดต Treeview และยอดรวม
        update_treeview(selected_tree, selected_pets)
        update_total()

    def confirm_payment():
        if not selected_pets:
            messagebox.showerror("Error", "ไม่มีรายการที่เลือกสำหรับชำระเงิน")
            return

        qr_window = tk.Toplevel()
        qr_window.title("ยืนยันการชำระเงิน")
        qr_window.geometry("600x650")
        qr_window.configure(bg="#3366CC")

        qr_path = "C:/projectCode/qr_code_me.png"  # ที่อยู่ของรูป QR code
        if os.path.exists(qr_path):
            qr_img = Image.open(qr_path)
            qr_img = qr_img.resize((250, 350))
            qr_photo = ImageTk.PhotoImage(qr_img)
            qr_label = tk.Label(qr_window, image=qr_photo)
            qr_label.image = qr_photo
            qr_label.pack(pady=10)

        tk.Label(qr_window, text="แนบรูปสลิปการโอน:", font=("Helvetica", 14), bg="#3366CC", fg="white").pack(pady=10)

        slip_path = tk.StringVar()

        def browse_file():
            file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")])
            if file_path:
                slip_path.set(file_path)
                file_label.config(text=file_path)

        # ✅ ปุ่มเลือกไฟล์
        browse_btn = tk.Button(qr_window, text="เลือกไฟล์", command=browse_file, bg="#FF9800", fg="white", font=("Helvetica", 12))
        browse_btn.pack(pady=5)

        # ✅ Label บอกประเภทไฟล์ที่รองรับ
        tk.Label(qr_window, text="ประเภทไฟล์ที่ใส่ได้: .png, .jpg, .jpeg", font=("Helvetica", 10), bg="#3366CC", fg="white").pack()

        # ✅ แสดง path ของไฟล์ที่เลือก
        file_label = tk.Label(qr_window, text="", wraplength=400, bg="#3366CC", fg="white")
        file_label.pack(pady=5)

        def submit_payment():
            if not slip_path.get():
                messagebox.showerror("Error", "กรุณาแนบรูปสลิปก่อนดำเนินการต่อ")
                return

            try:
                total_cost = sum(float(pet[4]) for pet in selected_pets)
                pets_copy = selected_pets.copy()

                # ✅ สร้างโฟลเดอร์เก็บสลิปหากยังไม่มี
                slip_dir = "C:/projectCode/slips"
                if not os.path.exists(slip_dir):
                    os.makedirs(slip_dir)

                # ✅ คัดลอกไฟล์สลิปไปไว้ในโฟลเดอร์
                original_path = slip_path.get()
                if not os.path.exists(original_path):
                    messagebox.showerror("Error", "ไม่พบไฟล์สลิปที่เลือก")
                    return

                slip_filename = f"slip_user{user[0]}_{datetime.now().strftime('%Y%m%d%H%M%S')}.jpg"
                saved_path = os.path.join(slip_dir, slip_filename)
                shutil.copy(original_path, saved_path)


                # ✅ อัปเดตฐานข้อมูลพร้อมบันทึก path
                for pet in selected_pets:
                    pet_id = pet[0]
                    cursor.execute("UPDATE pets SET payment_status = 'paid', slip_path = ? WHERE pet_id = ?", (saved_path, pet_id))
                conn.commit()

                generate_receipt(user, pets_copy, total_cost)

                selected_pets.clear()
                update_treeview(selected_tree, [])
                update_treeview(unpaid_tree, load_unpaid_pets())
                update_total()

                qr_window.destroy()
                

            except Exception as e:
                messagebox.showerror("Error", f"เกิดข้อผิดพลาด: {e}")


        tk.Button(qr_window, text="ยืนยันการแนบสลิปและสร้างใบเสร็จ",
                font=("Helvetica", 14), bg="#33CC33", fg="white",
                command=submit_payment).pack(pady=20)

                


            

    # ----------------หน้าต่างหลักของหหน้าที่เลือกชำระเงิน--------------ต่อจากข้าง
    
    dashboard = tk.Tk()
    dashboard.title("การชำระเงิน")
    dashboard.geometry("1280x720+100+50")  # ขนาดหน้าต่าง

    # ส่วนที่ 1: รายการที่ยังไม่ได้ชำระ
    unpaid_frame = tk.LabelFrame(dashboard, text="รายการที่ยังไม่ได้ชำระ", font=("Helvetica", 16))
    unpaid_frame.place(x=20, y=20, width=600, height=600)

    unpaid_tree = ttk.Treeview(unpaid_frame, columns=("ID", "ชื่อ", "ประเภท", "พันธุ์", "ค่าใช้จ่าย"), show="headings")
    
    # ตั้งหัวคอลัมน์
    unpaid_tree.heading("ID", text="ID")
    unpaid_tree.heading("ชื่อ", text="ชื่อ")
    unpaid_tree.heading("ประเภท", text="ประเภท")
    unpaid_tree.heading("พันธุ์", text="พันธุ์")
    unpaid_tree.heading("ค่าใช้จ่าย", text="ค่าใช้จ่าย")
    
    # ตั้งชขนาดคอลัมน์
    unpaid_tree.column("ID", width=50)
    unpaid_tree.column("ชื่อ", width=100)
    unpaid_tree.column("ประเภท", width=100)
    unpaid_tree.column("พันธุ์", width=120)
    unpaid_tree.column("ค่าใช้จ่าย", width=100)
    

    # เพิ่ม Scrollbar
    scroll_y = tk.Scrollbar(unpaid_frame, orient="vertical", command=unpaid_tree.yview)
    unpaid_tree.configure(yscrollcommand=scroll_y.set)
    unpaid_tree.pack(fill="both", expand=True, side="left")
    scroll_y.pack(fill="y", side="right")

    # ดึงข้อมูลและอัปเดต Treeview
    update_treeview(unpaid_tree, load_unpaid_pets())

    # ปุ่มเพิ่มรายการไปยัง 'รายการที่เลือก'
    tk.Button(dashboard, text="เพิ่มในรายการที่เลือก", bg="#03A9F4", fg="white", font=("Helvetica", 14), command=add_to_selected).place(x=220, y=650)

    # ส่วนที่ 2: รายการที่เลือกไว้
    selected_frame = tk.LabelFrame(dashboard, text="รายการที่เลือก", font=("Helvetica", 16))
    selected_frame.place(x=650, y=20, width=600, height=600)

    selected_tree = ttk.Treeview(selected_frame, columns=("ID", "ชื่อ", "ประเภท", "พันธุ์", "ค่าใช้จ่าย"), show="headings")
     # ตั้งชื่อคอลัมน์
    selected_tree.heading("ID", text="ID")
    selected_tree.heading("ชื่อ", text="ชื่อ")
    selected_tree.heading("ประเภท", text="ประเภท")
    selected_tree.heading("พันธุ์", text="พันธุ์")
    selected_tree.heading("ค่าใช้จ่าย", text="ค่าใช้จ่าย")
    
    # ตั้งขนาดคอลัมน์
    selected_tree.column("ID", width=50)
    selected_tree.column("ชื่อ", width=100)
    selected_tree.column("ประเภท", width=100)
    selected_tree.column("พันธุ์", width=120)
    selected_tree.column("ค่าใช้จ่าย", width=100)


    # เพิ่ม Scrollbar
    scroll_y2 = tk.Scrollbar(selected_frame, orient="vertical", command=selected_tree.yview)
    selected_tree.configure(yscrollcommand=scroll_y2.set)
    selected_tree.pack(fill="both", expand=True, side="left")
    scroll_y2.pack(fill="y", side="right")

    # ปุ่มลบรายการออกจาก 'รายการที่เลือก'
    tk.Button(dashboard, text="ลบจากรายการที่เลือก", bg="#FF5722", fg="white", font=("Helvetica", 14), command=remove_from_selected).place(x=770, y=650)

    # ปุ่มยืนยันการชำระเงิน
    tk.Button(dashboard, text=" ยืนยันการชำระเงิน ", bg="#33CC33", fg="white", font=("Helvetica", 14), command=confirm_payment).place(x=970, y=650)

    # ปุ่มปิดหน้าต่าง
    tk.Button(dashboard, text="ปิดหน้าต่าง", bg="#FF9800", fg="white", font=("Helvetica", 14), command=dashboard.destroy).place(x=1150, y=650)

    # แสดงยอดรวม
    total_label = tk.Label(dashboard, text="ยอดรวม: 0.00 บาท", font=("Helvetica", 16), bg="#f0f0f0")
    total_label.place(x=650, y=620)

    dashboard.mainloop()







# ------------------ ฟังก์ชันดูประวัติการฝากสัตว์เลี้ยง --------------------


def view_deposit_history(user):
    history_window = tk.Toplevel()
    history_window.title("ประวัติการฝากสัตว์เลี้ยง")
    history_window.geometry("1100x600+400+100")  # ขยายความกว้างอีกนิด

    # เพิ่มคอลัมน์ "วันที่ทำรายการ"
    columns = ("ชื่อ", "ประเภท", "พันธุ์", "น้ำหนัก", "ประเภทบริการ", "ค่าใช้จ่าย",
               "เริ่มฝาก", "สิ้นสุด", "จำนวนวัน", "ทำรายการเมื่อ")
    
    tree = ttk.Treeview(history_window, columns=columns, show="headings")

    # ตั้งชื่อหัวตาราง
    for col in columns:
        tree.heading(col, text=col)

    # ปรับความกว้างคอลัมน์
    tree.column("ชื่อ", width=100)
    tree.column("ประเภท", width=100)
    tree.column("พันธุ์", width=100)
    tree.column("น้ำหนัก", width=80)
    tree.column("ประเภทบริการ", width=120)
    tree.column("ค่าใช้จ่าย", width=100)
    tree.column("เริ่มฝาก", width=120)
    tree.column("สิ้นสุด", width=120)
    tree.column("จำนวนวัน", width=90)
    tree.column("ทำรายการเมื่อ", width=150)

    tree.pack(fill="both", expand=True)

    # ดึงข้อมูลจากฐานข้อมูล
    cursor.execute("""
        SELECT pet_name, pet_type, pet_breed, pet_weight,
               service_type, service_cost, start_date, end_date,
               (julianday(end_date) - julianday(start_date)) + 1 AS duration,
               date
        FROM pets
        WHERE customer_id = ?
    """, (user[0],))

    pets = cursor.fetchall()

    for pet in pets:
        formatted_cost = f"{pet[5]:,.0f}"  # service_cost
        duration = int(pet[8]) if pet[8] else "-"
        tree.insert("", "end", values=(
            pet[0], pet[1], pet[2], pet[3], pet[4],
            formatted_cost, pet[6], pet[7], duration, pet[9]  # pet[9] คือ date
        ))

    history_window.mainloop()


#------------------ ฟังก์ชันแก้ไขข้อมูลผู้ใช้ -------------------------------

def edit_user_info(user, conn, user_info_labels):
    cursor = conn.cursor()

    def save_user_info():
        new_name = entry_name.get().strip()
        new_address = entry_address.get().strip()
        new_phone = entry_phone.get().strip()

        if not new_name or not new_address or not new_phone:
            messagebox.showerror("Error", "กรุณากรอกข้อมูลให้ครบถ้วน")
            return

        if not new_phone.isdigit():
            messagebox.showerror("Error", "กรุณากรอกเบอร์โทรศัพท์ให้ถูกต้อง (ตัวเลขเท่านั้น)")
            return

        try:
            cursor.execute("""
               UPDATE customers SET name = ?, address = ?, phone = ? WHERE customer_id = ?
            """, (new_name, new_address, new_phone, user[0]))
            conn.commit()

            cursor.execute("SELECT * FROM customers WHERE customer_id = ?", (user[0],))
            updated_user = cursor.fetchone()

            if updated_user:
                messagebox.showinfo("Success", "แก้ไขข้อมูลสำเร็จแล้ว")
                edit_window.destroy()

                # อัปเดตข้อมูลใน Label
                user_info_labels['name'].config(text=f"ชื่อ: {updated_user[1][22]}")
                user_info_labels['address'].config(text=f"ที่อยู่: {updated_user[2][22]}")
                user_info_labels['phone'].config(text=f"เบอร์โทร: {updated_user[3]}")

            else:
                messagebox.showerror("Error", "ไม่พบข้อมูลที่อัปเดต กรุณาลองใหม่")

        except sqlite3.Error as e:
            messagebox.showerror("Error", f"เกิดข้อผิดพลาดในการบันทึก: {e}")

        finally:
            cursor.close()

    # สร้างหน้าต่างแก้ไขข้อมูล
    edit_window = tk.Toplevel()
    edit_window.title("แก้ไขข้อมูลส่วนตัว")
    edit_window.geometry("400x200+800+300")  # ขยายขนาดหน้าต่าง   
    edit_window.configure(bg="#3366CC")

    # กรอบฟอร์ม
    form_frame = tk.Frame(edit_window, padx=20, pady=20 ,bg="#3366CC" )
    form_frame.pack(fill="both", expand=True)

    # ชื่อ
    tk.Label(form_frame, text="   ชื่อ    :", font=("Helvetica", 12)).grid(row=0, column=0, padx=10, pady=5, sticky="e")
    entry_name = tk.Entry(form_frame, font=("Helvetica", 12), width=30)
    entry_name.grid(row=0, column=1, padx=10, pady=5)
    entry_name.insert(0, user[1])

    # ที่อยู่
    tk.Label(form_frame, text="  ที่อยู่   :", font=("Helvetica", 12)).grid(row=1, column=0, padx=10, pady=5, sticky="e")
    entry_address = tk.Entry(form_frame, font=("Helvetica", 12), width=30)
    entry_address.grid(row=1, column=1, padx=10, pady=5)
    entry_address.insert(0, user[2])

    # เบอร์โทร
    tk.Label(form_frame, text="เบอร์โทร:", font=("Helvetica", 12)).grid(row=2, column=0, padx=10, pady=5, sticky="e")
    entry_phone = tk.Entry(form_frame, font=("Helvetica", 12), width=30)
    entry_phone.grid(row=2, column=1, padx=10, pady=5)
    entry_phone.insert(0, user[3])

    # ปุ่มบันทึก
    save_button = tk.Button(form_frame, text="บันทึก", command=save_user_info, bg="#FFFF66", fg="black",
                            font=("Helvetica", 12, "bold"), padx=10, pady=5, width=15)
    save_button.grid(row=3, column=0, columnspan=2, pady=15)

    # ปรับขนาดคอลัมน์
    form_frame.grid_columnconfigure(0, weight=1)
    form_frame.grid_columnconfigure(1, weight=2)









#ฟังก์ชั่นเพิ่มสัตว์ในห้อง
def add_pet_to_room(room_id, pet_name, pet_type, pet_breed, pet_weight):
    # ตรวจสอบจำนวนสัตว์ในห้อง
    cursor.execute("SELECT current_occupancy, max_capacity FROM rooms WHERE room_id = ?", (room_id,))
    result = cursor.fetchone()
    if result:
        current_occupancy, max_capacity = result
        if current_occupancy >= max_capacity:
            messagebox.showerror("Error", "ห้องพักเต็มแล้ว ไม่สามารถเพิ่มสัตว์เลี้ยงได้")
            return
    
    # เพิ่มสัตว์เลี้ยงในห้อง
    try:
        cursor.execute("INSERT INTO pets (room_id, pet_name, pet_type, pet_breed, pet_weight) VALUES (?, ?, ?, ?, ?)",
                       (room_id, pet_name, pet_type, pet_breed, pet_weight))
        cursor.execute("UPDATE rooms SET current_occupancy = current_occupancy + 1 WHERE room_id = ?", (room_id,))
        conn.commit()
        messagebox.showinfo("Success", "เพิ่มสัตว์เลี้ยงในห้องเรียบร้อยแล้ว")
    except sqlite3.Error as e:
        messagebox.showerror("Error", f"เกิดข้อผิดพลาด: {e}")
def get_available_rooms(room_type):
    cursor.execute("""
        SELECT room_id, room_name 
        FROM rooms 
        WHERE room_type = ? AND current_occupancy < max_capacity
    """, (room_type,))
    return cursor.fetchall()

def show_available_rooms():
    def display_rooms():
        room_type = room_type_var.get()  # รับค่าประเภทห้อง
        available_rooms = get_available_rooms(room_type)
        if not available_rooms:
            messagebox.showinfo("Info", "ไม่มีห้องว่างสำหรับประเภทนี้")
            return

        # แสดงห้องที่ว่าง
        for room_id, room_name in available_rooms:
            tk.Button(room_window, text=f"Room: {room_name}", 
                      command=lambda r=room_id: select_room(r)).pack(pady=5)

    room_window = tk.Toplevel()
    room_window.title("เลือกประเภทห้อง")

    tk.Label(room_window, text="เลือกประเภทห้อง:").pack(pady=10)
    room_type_var = tk.StringVar(value="S")
    tk.Radiobutton(room_window, text="S", variable=room_type_var, value="S").pack(anchor="w")
    tk.Radiobutton(room_window, text="M", variable=room_type_var, value="M").pack(anchor="w")
    tk.Radiobutton(room_window, text="L", variable=room_type_var, value="L").pack(anchor="w")
    tk.Button(room_window, text="แสดงห้องว่าง", command=display_rooms).pack(pady=10)


def select_room(room_id):
    # เปิดหน้าต่างเพื่อเพิ่มสัตว์เลี้ยงในห้องที่เลือก
    add_pet_window = tk.Toplevel()
    add_pet_window.title("เพิ่มสัตว์เลี้ยงในห้อง")

    tk.Label(add_pet_window, text="ชื่อสัตว์:").grid(row=0, column=0, padx=10, pady=5)
    entry_pet_name = tk.Entry(add_pet_window)
    entry_pet_name.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(add_pet_window, text="ประเภทสัตว์:").grid(row=1, column=0, padx=10, pady=5)
    entry_pet_type = tk.Entry(add_pet_window)
    entry_pet_type.grid(row=1, column=1, padx=10, pady=5)

    tk.Label(add_pet_window, text="พันธุ์สัตว์:").grid(row=2, column=0, padx=10, pady=5)
    entry_pet_breed = tk.Entry(add_pet_window)
    entry_pet_breed.grid(row=2, column=1, padx=10, pady=5)

    tk.Label(add_pet_window, text="น้ำหนักสัตว์ (kg):").grid(row=3, column=0, padx=10, pady=5)
    entry_pet_weight = tk.Entry(add_pet_window)
    entry_pet_weight.grid(row=3, column=1, padx=10, pady=5)

    def save_pet():
        pet_name = entry_pet_name.get()
        pet_type = entry_pet_type.get()
        pet_breed = entry_pet_breed.get()
        try:
            pet_weight = float(entry_pet_weight.get())
            add_pet_to_room(room_id, pet_name, pet_type, pet_breed, pet_weight)
            add_pet_window.destroy()
        except ValueError:
            messagebox.showerror("Error", "กรุณากรอกข้อมูลน้ำหนักสัตว์ให้ถูกต้อง")

    tk.Button(add_pet_window, text="เพิ่มสัตว์เลี้ยง", command=save_pet).grid(row=4, column=0, columnspan=2, pady=10)




#------------------------------------------ FoR ADMIN ONLY -----------------------------------------

#------------------ ตรงนี้ต้องเอาของโบ็ทมาใส่ตรงนี้แล้วเราก็ทำจจากอันนั้เนแหละ------------------



def admin_menu(user):
    admin_window = tk.Tk()
    admin_window.title(f"Admin Panel - {user[1]}")
    admin_window.geometry("1200x700+150+50")    # ขนาดหน้าต่าง
    
    def on_admin_close():
        """ฟังก์ชันสำหรับปิดหน้าต่าง Admin"""
        admin_window.destroy()
        login_window.destroy()  # ปิดหน้าต่าง login ด้วย

    admin_window.protocol("WM_DELETE_WINDOW", on_admin_close)
    

    # ใช้ Notebook (Tab Interface)
    notebook = ttk.Notebook(admin_window)
    notebook.pack(fill="both", expand=True)
    
     

    # -------------------- 🏨 TAB 1: สถานะห้องพัก --------------------
    room_frame = tk.Frame(notebook, bg="#FFEBEE")  # ✅ ใช้ tk.Frame เพื่อกำหนดสี
    notebook.add(room_frame, text="สถานะห้องพัก")

    tk.Label(room_frame, text="สถานะห้องพัก", font=("Helvetica", 15), bg="#FFEBEE").pack(pady=10)
        


    tree_rooms = ttk.Treeview(room_frame, columns=(
            "ชื่อห้อง", "ประเภท", "สถานะ", "ชื่อสัตว์เลี้ยง", "ชื่อผู้ฝาก", 
            "วันที่เริ่มฝาก", "วันที่สิ้นสุด", "จำนวนวัน", "วันที่ทำรายการ"
            ), show="headings")

    tree_rooms.heading("ชื่อห้อง", text="ชื่อห้อง")
    tree_rooms.heading("ประเภท", text="ประเภท")
    tree_rooms.heading("สถานะ", text="สถานะ")
    tree_rooms.heading("ชื่อสัตว์เลี้ยง", text="ชื่อสัตว์เลี้ยง")
    tree_rooms.heading("ชื่อผู้ฝาก", text="ชื่อผู้ฝาก")
    tree_rooms.heading("วันที่เริ่มฝาก", text="วันที่เริ่มฝาก")
    tree_rooms.heading("วันที่สิ้นสุด", text="วันที่สิ้นสุด")
    tree_rooms.heading("จำนวนวัน", text="จำนวนวัน")
    tree_rooms.heading("วันที่ทำรายการ", text="วันที่ทำรายการ")
    tree_rooms.pack(fill="both", expand=True)

    tree_rooms.column("ชื่อห้อง", width=100)
    tree_rooms.column("ประเภท", width=100) 
    tree_rooms.column("สถานะ", width=100)
    tree_rooms.column("ชื่อสัตว์เลี้ยง", width=150)
    tree_rooms.column("ชื่อผู้ฝาก", width=150)
    tree_rooms.column("วันที่เริ่มฝาก", width=120)
    tree_rooms.column("วันที่สิ้นสุด", width=120)
    tree_rooms.column("จำนวนวัน", width=100)
    tree_rooms.column("วันที่ทำรายการ", width=150)
    tree_rooms.pack(fill="both", expand=True)    


    def load_rooms():
        tree_rooms.delete(*tree_rooms.get_children())
        cursor.execute("""
                SELECT r.room_name, r.room_type, r.current_occupancy, r.max_capacity,
                    p.pet_name, c.name,
                    p.start_date, p.end_date, p.date
                FROM rooms r
                LEFT JOIN pets p ON r.room_id = p.room_id
                LEFT JOIN customers c ON p.customer_id = c.customer_id
                ORDER BY r.room_name
        """)
        rooms = cursor.fetchall()

        for room in rooms:
            room_name = room[0]
            room_type = room[1]
            current = room[2]
            max_cap = room[3]
            pet_name = room[4] if room[4] else "-"
            customer_name = room[5] if room[5] else "-"
            start_date = room[6] if room[6] else "-"
            end_date = room[7] if room[7] else "-"
            created_date = room[8] if room[8] else "-"

            # คำนวณจำนวนวัน
            try:
                d1 = datetime.strptime(start_date, "%Y-%m-%d")
                d2 = datetime.strptime(end_date, "%Y-%m-%d")
                duration = (d2 - d1).days
            except:
                duration = "-"

            status = "เต็ม" if current >= max_cap else "ว่าง"

            tree_rooms.insert("", "end", values=(
                room_name, room_type, status,
                pet_name, customer_name,
                start_date, end_date, duration, created_date
            ))

    load_rooms()



    # -------------------- 🐾 TAB 2: รายการสัตว์เลี้ยง --------------------

    pets_frame = tk.Frame(notebook, bg="#E3F2FD")
    notebook.add(pets_frame, text="รายการสัตว์เลี้ยง")

    tk.Label(pets_frame, text="รายการสัตว์เลี้ยง", font=("Helvetica", 15), bg="#E3F2FD").pack(pady=10)

    tree_pets = ttk.Treeview(pets_frame, columns=("ID", "ชื่อสัตว์", "ประเภท", "พันธุ์", "น้ำหนัก", "ห้องพัก","ชื่อผู้ฝาก"), show="headings")
    tree_pets.heading("ID", text="ID")
    tree_pets.heading("ชื่อสัตว์", text="ชื่อสัตว์")
    tree_pets.heading("ประเภท", text="ประเภท")
    tree_pets.heading("พันธุ์", text="พันธุ์")
    tree_pets.heading("น้ำหนัก", text="น้ำหนัก (kg)")
    tree_pets.heading("ห้องพัก", text="ห้องพัก")
    tree_pets.heading("ชื่อผู้ฝาก", text="ชื่อผู้ฝาก")
    tree_pets.pack(fill="both", expand=True)

    # ปรับขนาดคอลัมน์
    tree_pets.column("ID", width=50)
    tree_pets.column("ชื่อสัตว์", width=100)
    tree_pets.column("ประเภท", width=100)
    tree_pets.column("พันธุ์", width=120)
    tree_pets.column("น้ำหนัก", width=100)
    tree_pets.column("ห้องพัก", width=100)
    tree_pets.column("ชื่อผู้ฝาก", width=150)
    tree_pets.pack(fill="both", expand=True)

    def load_pets():
        tree_pets.delete(*tree_pets.get_children())

        cursor.execute("""
            SELECT pets.pet_id, pets.pet_name, pets.pet_type, pets.pet_breed, pets.pet_weight,
                rooms.room_name, customers.name
            FROM pets
            LEFT JOIN rooms ON pets.room_id = rooms.room_id
            LEFT JOIN customers ON pets.customer_id = customers.customer_id
        """)
        pets = cursor.fetchall()

        for pet in pets:
            tree_pets.insert("", "end", values=pet)

    def delete_pet():
        selected_items = tree_pets.selection()
        if not selected_items:
            messagebox.showerror("Error", "กรุณาเลือกสัตว์เลี้ยงที่ต้องการลบ")
            return
    
        pet_ids = []
        room_ids = {}
        for item in selected_items:
            pet_data = tree_pets.item(item, "values")
            pet_id = pet_data[0]
            room_id = pet_data[5] if len(pet_data) > 5 else None
            pet_ids.append(pet_id)
            if room_id:
                room_ids[room_id] = room_ids.get(room_id, 0) + 1
    
        try:
            # ลบสัตว์เลี้ยงจากตาราง pets
            cursor.executemany("DELETE FROM pets WHERE pet_id = ?", [(pid,) for pid in pet_ids])
    
            # อัพเดทค่า current_occupancy ในตาราง rooms
            for room_id, count in room_ids.items():
                cursor.execute("UPDATE rooms SET current_occupancy = current_occupancy - ? WHERE room_id = ?", (count, room_id))
    
            # รีเซ็ตค่า current_occupancy เป็น 0 หากไม่มีสัตว์เลี้ยงในห้อง
            cursor.execute("UPDATE rooms SET current_occupancy = 0 WHERE room_id NOT IN (SELECT DISTINCT room_id FROM pets)")
    
            conn.commit()
    
            # โหลดข้อมูลใหม่
            load_pets()
            load_rooms()  # อัพเดท Treeview ของห้องพัก
            messagebox.showinfo("Success", "ลบสัตว์เลี้ยงที่เลือกเรียบร้อย")
        except sqlite3.Error as e:
            messagebox.showerror("Error", f"เกิดข้อผิดพลาดในการลบสัตว์เลี้ยง: {e}")

    tk.Button(pets_frame, text="ลบสัตว์เลี้ยงที่เลือก", command=delete_pet, bg="red", fg="white").pack(pady=5)

    load_pets()


   

    # -------------------- 👤 TAB 3: การจัดการผู้ใช้ --------------------
 
    users_frame = tk.Frame(notebook, bg="#E8F5E9")
    notebook.add(users_frame, text="การจัดการผู้ใช้")

    tk.Label(users_frame, text="การจัดการผู้ใช้", font=("Helvetica", 15), bg="#E8F5E9").pack(pady=10)

    # Treeview สำหรับแสดงข้อมูลผู้ใช้
    tree_users = ttk.Treeview(users_frame, columns=("ID", "ชื่อ", "ที่อยู่", "เบอร์โทร", "Username", "Role"), show="headings")
    tree_users.heading("ID", text="ID")
    tree_users.heading("ชื่อ", text="ชื่อ")
    tree_users.heading("ที่อยู่", text="ที่อยู่")
    tree_users.heading("เบอร์โทร", text="เบอร์โทร")
    tree_users.heading("Username", text="Username")
    tree_users.heading("Role", text="Role")
    tree_users.pack(fill="both", expand=True)

    tree_users.column("ID", width=50)
    tree_users.column("ชื่อ", width=150)
    tree_users.column("ที่อยู่", width=200)
    tree_users.column("เบอร์โทร", width=100)
    tree_users.column("Username", width=100)
    tree_users.column("Role", width=100)
    tree_users.pack(fill="both", expand=True)

# ฟังก์ชันเมื่อคลิกที่ผู้ใช้
    def on_user_click(event):
        selected_item = tree_users.selection()
        if not selected_item:
           return

    # ดึงข้อมูลผู้ใช้ที่เลือก
        user_id = tree_users.item(selected_item, "values")[0]

    # เปิดหน้าต่างใหม่เพื่อแสดงรายชื่อสัตว์เลี้ยงและห้องพัก
        show_pets_window(user_id)

# ผูกเหตุการณ์เมื่อคลิกที่ผู้ใช้
    tree_users.bind("<ButtonRelease-1>", on_user_click)

    def load_users():
        tree_users.delete(*tree_users.get_children())
        cursor.execute("SELECT customer_id, name, address, phone, username, role1 FROM customers")
        users = cursor.fetchall()
        for user in users:
            tree_users.insert("", "end", values=user)

    def delete_user():
        selected_items = tree_users.selection()
        if not selected_items:
           messagebox.showerror("Error", "กรุณาเลือกผู้ใช้ที่ต้องการลบ")
           return
    
        user_ids = [tree_users.item(item, "values")[0] for item in selected_items]
        cursor.executemany("DELETE FROM customers WHERE customer_id = ?", [(uid,) for uid in user_ids])
        conn.commit()
    
        load_users()
        messagebox.showinfo("Success", "ลบผู้ใช้ที่เลือกเรียบร้อย")
    load_users()

# ฟังก์ชันแสดงหน้าต่างใหม่สำหรับรายชื่อสัตว์เลี้ยงและห้องพัก
    def show_pets_window(user_id):
        pets_window = tk.Toplevel()
        pets_window.title("รายละเอียดสัตว์เลี้ยงของลูกค้า")
        pets_window.geometry("1000x400")

        tree_pets = ttk.Treeview(
            pets_window,
            columns=("ชื่อสัตว์", "ประเภท", "พันธุ์", "น้ำหนัก", "ห้องพัก", "เริ่มฝาก", "สิ้นสุด", "จำนวนวัน", "ดูสลิป"),
            show="headings"
        )

        tree_pets.heading("ชื่อสัตว์", text="ชื่อสัตว์")
        tree_pets.heading("ประเภท", text="ประเภท")
        tree_pets.heading("พันธุ์", text="พันธุ์")
        tree_pets.heading("น้ำหนัก", text="น้ำหนัก (kg)")
        tree_pets.heading("ห้องพัก", text="ห้องพัก")
        tree_pets.heading("เริ่มฝาก", text="เริ่มฝาก")
        tree_pets.heading("สิ้นสุด", text="สิ้นสุด")
        tree_pets.heading("จำนวนวัน", text="จำนวนวัน")
        tree_pets.heading("ดูสลิป", text="ดูสลิป")
        tree_pets.pack(fill="both", expand=True)

                # ✅ เพิ่มความกว้างของคอลัมน์
        tree_pets.column("ชื่อสัตว์", width=120)
        tree_pets.column("ประเภท", width=100)
        tree_pets.column("พันธุ์", width=120)
        tree_pets.column("น้ำหนัก", width=100)
        tree_pets.column("ห้องพัก", width=100)
        tree_pets.column("เริ่มฝาก", width=100)
        tree_pets.column("สิ้นสุด", width=100)
        tree_pets.column("จำนวนวัน", width=90)
        tree_pets.column("ดูสลิป", width=80)

        tree_pets.pack(fill="both", expand=True)

        # ✅ เพิ่ม Scrollbar แนวนอน
        scroll_x = tk.Scrollbar(pets_window, orient="horizontal", command=tree_pets.xview)
        tree_pets.configure(xscrollcommand=scroll_x.set)
        scroll_x.pack(fill="x", side="bottom")

        # ดึงข้อมูลจากฐานข้อมูล
        cursor.execute("""
            SELECT p.pet_id, p.pet_name, p.pet_type, p.pet_breed, p.pet_weight,
                r.room_name, p.start_date, p.end_date, p.slip_path
            FROM pets p
            LEFT JOIN rooms r ON p.room_id = r.room_id
            WHERE p.customer_id = ?
        """, (user_id,))
        pets = cursor.fetchall()

        for pet in pets:
            pet_id, name, type_, breed, weight, room, start, end, slip_path = pet
            try:
                d1 = datetime.strptime(start, "%Y-%m-%d")
                d2 = datetime.strptime(end, "%Y-%m-%d")
                day_count = (d2 - d1).days
            except:
                day_count = "-"
            # เพิ่ม tag เพื่อนำ pet_id ไปใช้ดูสลิป
            tree_pets.insert("", "end", values=(
                name, type_, breed, weight, room, start, end, day_count, "📷 ดูสลิป"
            ), tags=(str(pet_id),))

        # ฟังก์ชันแสดงรูปสลิป
        def show_slip(pet_id):
            cursor.execute("SELECT slip_path FROM pets WHERE pet_id = ?", (pet_id,))
            result = cursor.fetchone()
            if result and result[0] and os.path.exists(result[0]):
                img = Image.open(result[0])
                img = img.resize((400, 500))
                img_tk = ImageTk.PhotoImage(img)

                win = tk.Toplevel()
                win.title("ดูสลิป")
                label = tk.Label(win, image=img_tk)
                label.image = img_tk
                label.pack()
            else:
                messagebox.showinfo("ไม่พบสลิป", "ไม่มีไฟล์สลิปสำหรับรายการนี้")

        # ผูก event การคลิกดูสลิป
        def on_click(event):
            selected = tree_pets.selection()
            if not selected:
                return

            col = tree_pets.identify_column(event.x)
            if col == "#9":  # คอลัมน์ที่ 9 คือ “ดูสลิป”
                item = selected[0]
                tags = tree_pets.item(item)["tags"]
                if tags:
                    pet_id = int(tags[0])  # ✅ ดึง pet_id จาก tag
                    show_slip(pet_id)

        tree_pets.bind("<ButtonRelease-1>", on_click)

        tk.Button(pets_window, text="   ปิด   ",bg="#DDE722" , command=pets_window.destroy).pack(pady=10)


    load_users()

    tk.Button(users_frame, text="รีเฟรชข้อมูลผู้ใช้", command=load_users, bg="blue", fg="white").pack(pady=5)
    tk.Button(users_frame, text="  ลบผู้ใช้ที่เลือก  ", command=delete_user, bg="red", fg="white").pack(pady=5)




    
    # -------------------- 💰 TAB 4: รายได้ทั้งหมด --------------------
    revenue_frame = tk.Frame(notebook, bg="#FFF3E0")
    notebook.add(revenue_frame, text="รายได้ทั้งหมด")

    tk.Label(revenue_frame, text="รายงานรายได้ทั้งหมด", font=("Helvetica", 15), bg="#FFF3E0").pack(pady=10)

    # --- ตัวแปรวัน ---
    start_date_var = tk.StringVar()
    end_date_var = tk.StringVar()

    # ---------------------- 🔼 กลุ่มควบคุมด้านบน ----------------------
    control_frame = tk.Frame(revenue_frame, bg="#FFF3E0")
    control_frame.pack(fill="x", padx=10, pady=5)

    # ปุ่มช่วงเวลา
    btn_today = tk.Button(control_frame, text="วันนี้", bg="#4CAF50", fg="white")
    btn_week = tk.Button(control_frame, text="สัปดาห์นี้", bg="#4CAF50", fg="white")
    btn_month = tk.Button(control_frame, text="เดือนนี้", bg="#4CAF50", fg="white")
    btn_today.pack(side="left", padx=5)
    btn_week.pack(side="left", padx=5)
    btn_month.pack(side="left", padx=5)

    # ปฏิทินเลือกวัน
    tk.Label(control_frame, text="จากวันที่:", bg="#FFF3E0").pack(side="left", padx=(20, 2))
    start_date_entry = DateEntry(control_frame, textvariable=start_date_var, width=10, date_pattern='yyyy-mm-dd')
    start_date_entry.pack(side="left")

    tk.Label(control_frame, text="ถึง:", bg="#FFF3E0").pack(side="left", padx=2)
    end_date_entry = DateEntry(control_frame, textvariable=end_date_var, width=10, date_pattern='yyyy-mm-dd')
    end_date_entry.pack(side="left")

    btn_search = tk.Button(control_frame, text="ค้นหา", bg="#2196F3", fg="white")
    btn_search.pack(side="left", padx=10)

    # --- ตารางแสดงข้อมูล ---
    columns = ("วันที่ทำรายการ", "ชื่อสัตว์", "ชื่อผู้ฝาก", "ประเภทบริการ", "เริ่มฝาก", "สิ้นสุด", "จำนวนวัน", "ค่าบริการ")
    tree = ttk.Treeview(revenue_frame, columns=columns, show="headings")
    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, anchor="center")
    tree.pack(fill="both", expand=True, padx=10, pady=5)

    summary_label = tk.Label(revenue_frame, text="รวมทั้งสิ้น: 0 รายการ / 0.00 บาท", font=("Helvetica", 14), bg="#FFF3E0")
    summary_label.pack(pady=5)

    # --- ปุ่มท้ายจอ ---
    btn_frame = tk.Frame(revenue_frame, bg="#FFF3E0")
    btn_frame.pack(pady=5)
    btn_pdf = tk.Button(btn_frame, text="พิมพ์ PDF", bg="#009688", fg="white")
    btn_refresh = tk.Button(btn_frame, text="รีเฟรช", bg="#FFC107", fg="black")
    btn_pdf.pack(side="left", padx=10)
    btn_refresh.pack(side="left", padx=10)

    # ---------------------- ⚖️ ฟังก์ชัน ----------------------
    def load_revenue_data(start_date, end_date):
        try:
            tree.delete(*tree.get_children())
            cursor.execute("""
                SELECT p.date, p.pet_name, c.name, p.service_type, p.start_date, p.end_date, p.service_cost
                FROM pets p
                JOIN customers c ON p.customer_id = c.customer_id
                WHERE p.payment_status = 'paid' AND date(p.date) BETWEEN ? AND ?
                ORDER BY p.date
            """, (start_date, end_date))
            rows = cursor.fetchall()

            total = 0
            for row in rows:
                date_, pet, customer, service_type, start, end, cost = row
                try:
                    d1 = datetime.strptime(start, "%Y-%m-%d")
                    d2 = datetime.strptime(end, "%Y-%m-%d")
                    days = (d2 - d1).days + 1
                except:
                    days = "-"
                tree.insert("", "end", values=(date_, pet, customer, service_type, start, end, days, f"{cost:,.2f}"))
                total += float(cost)
            summary_label.config(text=f"รวมทั้งสิ้น: {len(rows)} รายการ / {total:,.2f} บาท")
        except Exception as e:
            messagebox.showerror("Error", f"โหลดข้อมูลไม่สำเร็จ: {e}")

    def set_range(start, end):
        start_date_var.set(start)
        end_date_var.set(end)
        start_date_entry.set_date(start)
        end_date_entry.set_date(end)
        load_revenue_data(start, end)

    def today_range():
        today = datetime.now().strftime("%Y-%m-%d")
        set_range(today, today)

    def week_range():
        today = datetime.now()
        start = (today - timedelta(days=today.weekday())).strftime('%Y-%m-%d')
        end = today.strftime('%Y-%m-%d')
        set_range(start, end)

    def month_range():
        today = datetime.now()
        start = today.replace(day=1).strftime('%Y-%m-%d')
        end = today.strftime('%Y-%m-%d')
        set_range(start, end)

    def on_start_date_selected(event):
        start = start_date_entry.get_date()
        min_end = start + timedelta(days=1)
        end_date_entry.config(mindate=min_end)
        if end_date_entry.get_date() < min_end:
            end_date_entry.set_date(min_end)

    start_date_entry.bind("<<DateEntrySelected>>", on_start_date_selected)

    def validate_and_search():
        s = start_date_entry.get_date()
        e = end_date_entry.get_date()
        if s >= e:
            messagebox.showerror("ผิดพลาด", "วันที่สิ้นสุดต้องมากกว่าวันเริ่มต้นอย่างน้อย 1 วัน")
        else:
            s_str = s.strftime("%Y-%m-%d")
            e_str = e.strftime("%Y-%m-%d")
            load_revenue_data(s_str, e_str)

    from tkinter import messagebox
    import os
    import webbrowser
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.styles import getSampleStyleSheet 


    def export_current_view_to_pdf(tree):
        # ✅ ลงทะเบียนฟอนต์ TH Sarabun
        font_path = os.path.abspath("C:/WINDOWS/Fonts/THSARABUN.TTF")
        pdfmetrics.registerFont(TTFont('THSarabun', font_path))

        # ✅ กำหนด path ไฟล์ PDF
        pdf_path = os.path.abspath("C:/projectCode/revenue_detail_report.pdf")
        doc = SimpleDocTemplate(pdf_path, pagesize=A4)
        elements = []

        styles = getSampleStyleSheet()
        title_style = styles['Title']
        title_style.fontName = 'THSarabun'
        title_style.fontSize = 24

        # ✅ หัวเอกสาร
        elements.append(Paragraph("ร้านพักสัตว์เลี้ยง HappyPet", title_style))
        elements.append(Paragraph("รายงานรายได้", title_style))
        elements.append(Spacer(1, 12))

        # ✅ ดึงข้อมูลจาก Treeview
        data = []
        headers = ["วันที่ทำรายการ", "ชื่อสัตว์", "ชื่อผู้ฝาก", "ประเภทบริการ", "เริ่มฝาก", "สิ้นสุด", "จำนวนวัน", "ค่าบริการ"]
        data.append(headers)

        for item in tree.get_children():
            row = [str(v) for v in tree.item(item, "values")]  
            data.append(row)

        # ✅ ตารางรายได้
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'THSarabun'),
            ('FONTSIZE', (0, 0), (-1, -1), 14),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 12))

        # ✅ สรุปยอดรวมจาก label
        text_summary = summary_label.cget("text")
        if isinstance(text_summary, tuple):  
            text_summary = " ".join(map(str, text_summary))
        
        # สร้างสไตล์ใหม่สำหรับภาษาไทย
        thai_style = ParagraphStyle(
            'ThaiNormal',
            fontName='THSarabun',
            fontSize=16,
            leading=20
        )

        elements.append(Paragraph(str(text_summary), thai_style))

        

        # ✅ บันทึก PDF
        doc.build(elements)

        # ✅ แสดงผล
        messagebox.showinfo("สำเร็จ", f"ส่งออกรายงานเรียบร้อยแล้ว:\n{pdf_path}")
        webbrowser.open(f"file:///{pdf_path}")


    # เชื่อมปุ่มกับฟังก์ชัน
    btn_today.config(command=today_range)
    btn_week.config(command=week_range)
    btn_month.config(command=month_range)
    btn_search.config(command=validate_and_search)
    btn_pdf.config(command=lambda: export_current_view_to_pdf(tree))
    btn_refresh.config(command=validate_and_search)

    # เริ่มต้นโหลดข้อมูลวันนี้
    today_range()





    

#---------------------- สร้างหน้าต่างแรก------------------------------

login_window = tk.Tk()
login_window.title("Login")
login_window.geometry("1920x1080")


#ฟังชันตรวจสอบการใส่ข้อมูล
def validate_login_input(username, password):
    """ฟังก์ชันตรวจสอบข้อมูล Username และ Password สำหรับการเข้าสู่ระบบ"""
    if not username or not password:
        messagebox.showerror("Error", "กรุณากรอก Username และ Password")
        return False
    if not (6 <= len(username) <= 20):
        messagebox.showerror("Error", "Username ต้องมีความยาวระหว่าง 6 ถึง 20 ตัวอักษร")
        return False
    if not (6 <= len(password) <= 20):
        messagebox.showerror("Error", "Password ต้องมีความยาวระหว่าง 6 ถึง 20 ตัวอักษร")
        return False
    if not username.isalnum():
        messagebox.showerror("Error", "Username ต้องมีเฉพาะตัวอักษรหรือตัวเลข")
        return False
    if not password.isalnum():
        messagebox.showerror("Error", "Password ต้องมีเฉพาะตัวอักษรหรือตัวเลข")
        return False
    return True

# -----------------ฟังก์ชันสำหรับการเข้าสู่ระบบ-----------------
def login_1():
    username = entry_username.get()
    password = entry_password.get()
    hashed_password = hash_password(password)

    if validate_login_input(username, password):
        cursor.execute("SELECT * FROM customers WHERE username = ? AND password = ?", (username, hashed_password))
        user = cursor.fetchone()
        
        if user:
            role1 = user[-1]  # Role อยู่ในคอลัมน์สุดท้าย
            if role1 == "admin":
                admin_menu(user)
            elif role1 == "user":
                login_window.destroy()
                main_menu(user, conn)
            else:
                messagebox.showerror("Error", "Role ไม่ถูกต้อง")
        else:
            messagebox.showerror("Error", "Invalid username or password")
def insert_pet(name, weight):
    if isinstance(name, tuple):
        name = name[0]
    if isinstance(weight, tuple):
        weight = weight[0]
    cursor.execute("INSERT INTO pet (name, weight) VALUES (?, ?)", (name, weight))
    conn.commit()

def select_pet(name):
    if isinstance(name, tuple):
        name = name[0]
    cursor.execute("SELECT * FROM pet WHERE name = ?", (name,))
    return cursor.fetchall()


# โหลดรูปภาพและปรับขนาด
image = Image.open(r"C:\projectCode\window_login_new.png")

resized_image = image.resize(( 1520, 780))  # ปรับขนาดให้เท่ากับหน้าต่าง
background_image = ImageTk.PhotoImage(resized_image)

# ใช้ Canvas และใส่ภาพพื้นหลัง
canvas = tk.Canvas(login_window, width=1920, height=1080)
canvas.pack(fill="both", expand=True)
canvas.create_image(0, 0, image=background_image, anchor="nw")

# สร้างกรอบสำหรับฟอร์ม
form_frame = tk.Frame(canvas, bg="#5CD0E1")
canvas.create_window(1253, 473, window=form_frame, anchor="center")  # วางกรอบให้อยู่ตรงกลาง


# สร้างกล่องข้อความ Username
entry_username = tk.Entry(canvas, font=("Helvetica", 20), width=25)
canvas.create_window(1150, 320, window=entry_username,)  # วางกล่องข้อความในตำแหน่งที่กำหนด

# สร้างกล่องข้อความ Password
entry_password = tk.Entry(canvas, font=("Helvetica", 20), width=25, show="*")
canvas.create_window(1150, 470, window=entry_password)  # วางกล่องข้อความในตำแหน่งที่กำหนด

# สร้างปุ่ม Login
login_button = tk.Button(canvas, text="  Login  ", font=("Helvetica", 20, "bold"), width=10, bg="#33CC33", fg="white",command=login_1)
canvas.create_window(1150, 550, window=login_button)  # วางปุ่มในตำแหน่งที่กำหนด

# สร้างปุ่ม Register
register_button = tk.Button(canvas, text="Register", font=("Helvetica", 20, "bold"), width=10, bg="#FFCC33", fg="white",command=register)
canvas.create_window(1150, 630, window=register_button)  # วางปุ่มในตำแหน่งที่กำหนด

login_window.mainloop()