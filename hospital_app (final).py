"""سامانه مدیریت بیمارستان | Hospital Management System
تک‌فایل: همه‌چیز (از جمله «پرونده کامل بیمار») داخل همین فایل است؛ به فایل دیگری نیاز ندارد.
اگر برنامه خطایی بدهد، متن کامل آن در فایل error.log کنار همین فایل ذخیره می‌شود.
نیازمندی‌ها:  pip install customtkinter pyodbc
"""
import datetime
import hashlib
import hmac
import json
import os
import secrets
import sys
import tkinter as tk
import traceback
from decimal import Decimal
from tkinter import ttk, messagebox

APP_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(APP_DIR, 'error.log')
SETTINGS_FILE = os.path.join(APP_DIR, 'settings.json')


def log_error(text):
    try:
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(f'\n===== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} =====\n{text}\n')
    except Exception:
        pass


def fatal(title, text):
    """نمایش خطا حتی وقتی هنوز هیچ پنجره‌ای ساخته نشده است."""
    log_error(text)
    print(text, file=sys.stderr)
    try:
        r = tk.Tk(); r.withdraw()
        messagebox.showerror(title, f'{text[-1500:]}\n\n(متن کامل در فایل زیر ذخیره شد)\n{LOG_FILE}')
        r.destroy()
    except Exception:
        pass


try:
    import customtkinter as ctk
except ImportError:
    fatal('پکیج نصب نیست', 'customtkinter نصب نیست.\nدر ترمینال بزنید:  pip install customtkinter')
    raise SystemExit(1)
try:
    import pyodbc
except ImportError:
    fatal('پکیج نصب نیست', 'pyodbc نصب نیست.\nدر ترمینال بزنید:  pip install pyodbc')
    raise SystemExit(1)

ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')

BG = '#0B1120'; PANEL = '#111B2E'; PANEL2 = '#17243A'; ACCENT = '#3B82F6'
TEXT = '#E5EDF8'; MUTED = '#8FA3BF'; GREEN = '#22C55E'; RED = '#EF4444'; AMBER = '#F59E0B'

# ------------------------------------------------------------------ منوها و دسترسی‌ها
GROUPS = [
    ('g_patient',  ['Patients', 'Admissions', 'DoctorOrders', 'Surgeries', 'MedicalHistory', 'EmergencyContacts']),
    ('g_care',     ['Appointments', 'Treatments', 'Prescriptions', 'LabTests', 'Medications']),
    ('g_finance',  ['Insurance', 'Bills', 'Payroll']),
    ('g_hospital', ['Departments', 'Rooms', 'Doctors', 'Nurses', 'Staff']),
    ('g_system',   ['Users']),
]
TABLE_KEYS = [t for _, ts in GROUPS for t in ts]

ROLE_TABLES = {
    'Admin': TABLE_KEYS,
    'Doctor': ['Patients', 'Admissions', 'DoctorOrders', 'Surgeries', 'MedicalHistory', 'Appointments',
               'Treatments', 'Prescriptions', 'LabTests', 'Medications', 'Departments', 'Rooms', 'Doctors'],
    'Nurse': ['Patients', 'Admissions', 'DoctorOrders', 'MedicalHistory', 'EmergencyContacts', 'Appointments',
              'Prescriptions', 'LabTests', 'Medications', 'Departments', 'Rooms'],
    'Receptionist': ['Patients', 'EmergencyContacts', 'Admissions', 'Appointments', 'Insurance', 'Bills',
                     'Departments', 'Rooms', 'Doctors'],
}

# ------------------------------------------------------------------ نام ستون‌ها (فارسی)
COLUMN_NAMES_FA = {
    'id': 'شناسه', 'name': 'نام', 'head_name': 'مسئول بخش', 'emp_count': 'تعداد کارکنان',
    'first_name': 'نام', 'last_name': 'نام خانوادگی', 'national_id': 'کد ملی', 'emp_type': 'نوع کارمند',
    'email': 'ایمیل', 'address': 'نشانی', 'dept_id': 'بخش', 'date_joining': 'تاریخ استخدام',
    'date_separation': 'تاریخ پایان همکاری', 'emp_id': 'کارمند', 'specialty': 'تخصص',
    'qualifications': 'مدرک تحصیلی', 'work_hours': 'ساعات کاری', 'years_experience': 'سال‌های سابقه',
    'hospital_branch': 'شعبه', 'phone': 'تلفن', 'father_name': 'نام پدر', 'birth_date': 'تاریخ تولد',
    'gender': 'جنسیت', 'blood_type': 'گروه خون', 'registration_date': 'تاریخ ثبت‌نام',
    'patient_id': 'بیمار', 'contact_name': 'نام مخاطب', 'relation': 'نسبت', 'account_no': 'شماره حساب',
    'iban': 'شماره شبا', 'salary': 'حقوق', 'bonus': 'پاداش', 'usage': 'نحوه مصرف', 'quantity': 'موجودی',
    'cost': 'هزینه', 'available': 'موجود', 'allergies': 'آلرژی‌ها', 'pre_conditions': 'بیماری‌های زمینه‌ای',
    'policy_number': 'شماره بیمه‌نامه', 'ins_code': 'کد بیمه', 'company': 'شرکت بیمه', 'plan_name': 'طرح بیمه',
    'coverage_percent': 'درصد پوشش', 'co_pay': 'سهم بیمار', 'end_date': 'تاریخ پایان', 'maternity': 'زایمان',
    'dental': 'دندان‌پزشکی', 'optical': 'عینک', 'fraud_flag': 'وضعیت تخلف', 'room_number': 'شماره اتاق',
    'room_type': 'نوع اتاق', 'room_id': 'اتاق', 'doctor_id': 'پزشک', 'admission_date': 'تاریخ پذیرش',
    'discharge_date': 'تاریخ ترخیص', 'symptoms': 'علائم بیماری', 'diagnosis': 'تشخیص', 'status': 'وضعیت',
    'admission_id': 'پذیرش', 'order_date': 'تاریخ دستور', 'order_text': 'دستور پزشک', 'surgeon_id': 'جراح',
    'surgery_name': 'نام عمل', 'surgery_date': 'تاریخ عمل', 'notes': 'توضیحات', 'technician_id': 'تکنسین',
    'test_name': 'نام آزمایش', 'test_date': 'تاریخ آزمایش', 'result': 'نتیجه', 'medication_id': 'دارو',
    'prescription_date': 'تاریخ نسخه', 'dosage': 'تعداد تجویز', 'instructions': 'دستور مصرف',
    'scheduled_on': 'زمان ثبت نوبت', 'appointment_date': 'تاریخ نوبت', 'appointment_time': 'ساعت نوبت',
    'reason_for_visit': 'علت مراجعه', 'treatment_type': 'نوع درمان', 'description': 'توضیحات',
    'treatment_date': 'تاریخ درمان', 'appointment_id': 'نوبت', 'insurance_id': 'بیمه‌نامه',
    'treatment_id': 'درمان', 'bill_date': 'تاریخ صورتحساب', 'room_cost': 'هزینه اتاق',
    'test_cost': 'هزینه آزمایش', 'med_cost': 'هزینه دارو', 'other_charges': 'سایر هزینه‌ها',
    'total': 'جمع کل', 'remaining_balance': 'مانده حساب', 'payment_method': 'روش پرداخت',
    'payment_status': 'وضعیت پرداخت', 'username': 'نام کاربری', 'password': 'رمز عبور', 'role': 'نقش کاربر',
}
LABEL_OVERRIDE = {
    ('Departments', 'name'): 'نام بخش', ('Medications', 'name'): 'نام دارو',
    ('Medications', 'cost'): 'قیمت واحد', ('Rooms', 'cost'): 'هزینه هر شب',
    ('LabTests', 'cost'): 'هزینه آزمایش', ('Treatments', 'cost'): 'هزینه درمان',
    ('Nurses', 'patient_id'): 'بیمار تحت مراقبت', ('Rooms', 'patient_id'): 'بیمار ساکن',
    ('Staff', 'national_id'): 'کد ملی', ('Doctors', 'phone'): 'تلفن پزشک',
}

VALUES_FA = {
    'Male': 'مرد', 'Female': 'زن',
    'Scheduled': 'زمان‌بندی‌شده', 'Completed': 'انجام‌شده', 'Cancelled': 'لغوشده',
    'Admitted': 'بستری', 'Discharged': 'ترخیص‌شده', 'Transferred': 'منتقل‌شده',
    'Active': 'فعال', 'Done': 'انجام‌شده', 'Planned': 'برنامه‌ریزی‌شده',
    'Cash': 'نقدی', 'Card': 'کارت', 'Insurance': 'بیمه', 'Online': 'آنلاین',
    'Paid': 'پرداخت‌شده', 'Pending': 'در انتظار پرداخت', 'Failed': 'ناموفق',
    'Admin': 'مدیر سیستم', 'Doctor': 'پزشک', 'Nurse': 'پرستار', 'Receptionist': 'مسئول پذیرش',
    'Technician': 'تکنسین', 'Other': 'سایر',
}
ENUM_COLS = {
    ('Patients', 'gender'): ['Male', 'Female'],
    ('Staff', 'emp_type'): ['Doctor', 'Nurse', 'Technician', 'Receptionist', 'Admin', 'Other'],
    ('Admissions', 'status'): ['Admitted', 'Discharged', 'Transferred'],
    ('DoctorOrders', 'status'): ['Active', 'Done', 'Cancelled'],
    ('Surgeries', 'status'): ['Planned', 'Done', 'Cancelled'],
    ('Appointments', 'status'): ['Scheduled', 'Completed', 'Cancelled'],
    ('Bills', 'payment_method'): ['Cash', 'Card', 'Insurance', 'Online'],
    ('Bills', 'payment_status'): ['Paid', 'Pending', 'Failed'],
    ('Users', 'role'): ['Admin', 'Doctor', 'Nurse', 'Receptionist'],
}

_DOCTOR_SQL = ("SELECT d.id, s.first_name + N' ' + s.last_name + N' (' + d.specialty + N')' "
               "FROM dbo.Doctors d JOIN dbo.Staff s ON s.id = d.emp_id ORDER BY d.id")
FK_LOOKUP = {
    'patient_id': "SELECT id, first_name + N' ' + last_name FROM dbo.Patients ORDER BY id",
    'doctor_id': _DOCTOR_SQL,
    'surgeon_id': _DOCTOR_SQL,
    'dept_id': "SELECT id, name FROM dbo.Departments ORDER BY id",
    'room_id': "SELECT id, room_number + N' - ' + room_type FROM dbo.Rooms ORDER BY id",
    'medication_id': "SELECT id, name FROM dbo.Medications ORDER BY id",
    'emp_id': "SELECT id, first_name + N' ' + last_name + N' (' + emp_type + N')' FROM dbo.Staff ORDER BY id",
    'technician_id': ("SELECT id, first_name + N' ' + last_name FROM dbo.Staff "
                      "WHERE emp_type = 'Technician' ORDER BY id"),
    'admission_id': ("SELECT a.id, CAST(a.id AS NVARCHAR(10)) + N' - ' + p.first_name + N' ' + p.last_name "
                     "FROM dbo.Admissions a JOIN dbo.Patients p ON p.id = a.patient_id ORDER BY a.id"),
    'appointment_id': ("SELECT a.id, CAST(a.id AS NVARCHAR(10)) + N' - ' + p.first_name + N' ' + p.last_name "
                       "FROM dbo.Appointments a JOIN dbo.Patients p ON p.id = a.patient_id ORDER BY a.id"),
    'insurance_id': "SELECT id, policy_number FROM dbo.Insurance ORDER BY id",
    'treatment_id': ("SELECT id, treatment_type + N' - ' + CAST(id AS NVARCHAR(10)) "
                     "FROM dbo.Treatments ORDER BY id"),
}

TYPE_HINT_FA = {'int': 'عدد', 'bigint': 'عدد', 'smallint': 'عدد', 'decimal': 'عدد', 'numeric': 'عدد',
                'float': 'عدد', 'date': 'تاریخ YYYY-MM-DD', 'datetime': 'تاریخ و ساعت YYYY-MM-DD HH:MM',
                'time': 'ساعت HH:MM', 'bit': 'بله / خیر', 'nvarchar': 'متن', 'varchar': 'متن'}
NUMERIC_TYPES = {'int', 'bigint', 'smallint', 'decimal', 'numeric', 'float', 'date', 'datetime', 'time'}
DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
NONE_LABEL = '—'

# ------------------------------------------------------------------ متن‌ها / Languages
STR = {
    'fa': {
        'window': 'HOSPITAL OS  |  سامانه مدیریت بیمارستان',
        'title': 'سامانه مدیریت بیمارستان', 'console': 'کنسول مدیریت',
        'dashboard': 'داشبورد', 'profile': 'پرونده کامل بیمار',
        'settings_section': 'تنظیمات سیستم', 'connection': 'اتصال به پایگاه داده', 'help': 'راهنما',
        'lang_btn': 'English', 'logout': 'خروج از حساب', 'switch_user': 'تعویض کاربر', 'refresh': 'بروزرسانی',
        'st_disc': 'قطع اتصال', 'st_ok': 'متصل به SQL Server', 'st_err': 'خطای اتصال',
        'g_patient': 'پرونده بیمار', 'g_care': 'خدمات درمانی', 'g_finance': 'مالی و بیمه',
        'g_hospital': 'ساختار بیمارستان', 'g_system': 'سیستم',
        'add': 'افزودن رکورد', 'edit': 'ویرایش انتخاب', 'delete': 'حذف انتخاب',
        'search': 'جستجو', 'search_ph': 'جستجو در اطلاعات جدول...',
        'dash_title': 'داشبورد مدیریتی', 'dash_sub': 'نمای کلی اطلاعات و عملکرد سامانه',
        'quick': 'دسترسی سریع', 'manage': 'مدیریت', 'sys_status': 'وضعیت سامانه',
        'db_conn': 'اتصال پایگاه داده', 'db_hint': 'برای اتصال، تنظیمات پایگاه داده را بررسی کنید.',
        'welcome': 'کاربر',
        'c_patients': 'بیماران', 'c_doctors': 'پزشکان', 'c_admitted': 'بیماران بستری',
        'c_scheduled': 'نوبت‌های فعال',
        'disclaimer': 'این نسخه برای پروژه آموزشی طراحی شده است. قبل از استفاده واقعی، امنیت، سطح دسترسی و پشتیبان‌گیری باید تکمیل شود.',
        'no_conn_t': 'اتصال برقرار نیست', 'no_conn_m': 'ابتدا از بخش تنظیمات به SQL Server متصل شوید.',
        'fetch_err': 'خطای دریافت اطلاعات', 'sel_t': 'انتخاب رکورد',
        'sel_m': 'ابتدا یک ردیف از جدول انتخاب کنید.', 'err': 'خطا',
        'denied_t': 'عدم دسترسی', 'denied_m': 'شما اجازه دسترسی به این بخش را ندارید.',
        'form_title': 'فرم اطلاعات', 'form_head': 'اطلاعات رکورد', 'save': 'ذخیره اطلاعات',
        'save_err': 'ذخیره ناموفق', 'pk_err': 'کلید اصلی جدول شناسایی نشد.', 'required': 'فیلد اجباری',
        'req_err': 'این فیلدها اجباری هستند:',
        'del_t': 'تأیید حذف', 'del_m': 'این رکورد حذف شود؟',
        'del_fk': 'این رکورد در جدول‌های دیگر استفاده شده و قابل حذف نیست.', 'del_err': 'حذف ناموفق',
        'del_self': 'حساب کاربری که با آن وارد شده‌اید را نمی‌توانید حذف کنید.',
        'conn_win': 'تنظیم اتصال SQL Server', 'conn_head': 'تنظیم اتصال پایگاه داده',
        'f_server': 'سرور (Server)', 'f_database': 'پایگاه داده (Database)', 'f_driver': 'درایور ODBC',
        'f_user': 'نام کاربری (Username)', 'f_pass': 'رمز عبور (Password)',
        'win_auth': 'استفاده از Windows Authentication', 'connect': 'برقراری اتصال',
        'conn_ok_t': 'اتصال موفق', 'conn_ok_m': 'اتصال به پایگاه داده برقرار شد.',
        'conn_fail': 'اتصال ناموفق', 'need_conn': 'ابتدا اتصال دیتابیس را برقرار کنید.',
        'login_sub': 'ورود به سامانه مدیریت بیمارستان', 'login_user': 'نام کاربری', 'login_pass': 'رمز عبور',
        'show_pass': 'نمایش رمز عبور', 'login_btn': 'ورود به سامانه',
        'login_empty': 'نام کاربری و رمز عبور را وارد کنید.', 'login_bad': 'نام کاربری یا رمز عبور اشتباه است.',
        'login_err': 'خطا در ورود: ', 'yes': 'بله', 'no': 'خیر',
        'help_text': ('۱) در SSMS فایل hospital_full.sql را کامل اجرا کنید (دیتابیس HOSPITAL_DB ساخته می‌شود).\n'
                      '۲) از تنظیمات، نام Server و Database و رمز را وارد کنید.\n'
                      '۳) با نام کاربری و رمز وارد شوید.\n'
                      '۴) از منوی کناری جدول موردنظر را باز کنید؛ برای دیدن همه‌ی اطلاعات یک بیمار «پرونده کامل بیمار» را بزنید.\n'
                      '۵) برای عوض کردن کاربر دکمه‌ی «تعویض کاربر» را بزنید.\n'
                      '۶) برای تغییر زبان، دکمه‌ی English را بزنید.\n\n'
                      'نکته: فیلدهای شناسه (Identity) خودکار مدیریت می‌شوند و فیلدهای ستاره‌دار اجباری هستند.'),
        'tables': {'Patients': 'بیماران', 'Admissions': 'پذیرش و بستری', 'DoctorOrders': 'دستورات پزشک',
                   'Surgeries': 'عمل‌های جراحی', 'MedicalHistory': 'سوابق پزشکی',
                   'EmergencyContacts': 'تماس اضطراری', 'Appointments': 'نوبت‌ها', 'Treatments': 'درمان‌ها',
                   'Prescriptions': 'نسخه‌ها', 'LabTests': 'آزمایشگاه', 'Medications': 'داروها',
                   'Insurance': 'بیمه', 'Bills': 'صورتحساب‌ها', 'Payroll': 'حقوق و دستمزد',
                   'Departments': 'بخش‌ها', 'Rooms': 'اتاق‌ها', 'Doctors': 'پزشکان', 'Nurses': 'پرستاران',
                   'Staff': 'کارکنان', 'Users': 'کاربران سیستم'},
    },
    'en': {
        'window': 'HOSPITAL OS  |  Hospital Management System',
        'title': 'Hospital Management System', 'console': 'MANAGEMENT CONSOLE',
        'dashboard': 'Dashboard', 'profile': 'Full Patient File',
        'settings_section': 'SYSTEM SETTINGS', 'connection': 'Database Connection', 'help': 'Help',
        'lang_btn': 'فارسی', 'logout': 'Log out', 'switch_user': 'Switch user', 'refresh': 'Refresh',
        'st_disc': 'Disconnected', 'st_ok': 'Connected to SQL Server', 'st_err': 'Connection error',
        'g_patient': 'PATIENT FILE', 'g_care': 'CARE', 'g_finance': 'FINANCE & INSURANCE',
        'g_hospital': 'HOSPITAL', 'g_system': 'SYSTEM',
        'add': 'Add Record', 'edit': 'Edit Selected', 'delete': 'Delete Selected',
        'search': 'Search', 'search_ph': 'Search in table data...',
        'dash_title': 'Management Dashboard', 'dash_sub': 'Overview of system data and activity',
        'quick': 'Quick Access', 'manage': 'Manage', 'sys_status': 'System Status',
        'db_conn': 'Database connection', 'db_hint': 'Check the database settings to connect.',
        'welcome': 'User',
        'c_patients': 'Patients', 'c_doctors': 'Doctors', 'c_admitted': 'Admitted now',
        'c_scheduled': 'Scheduled visits',
        'disclaimer': 'This version is built for an educational project. Security, access control and backups must be completed before real-world use.',
        'no_conn_t': 'Not connected', 'no_conn_m': 'Please connect to SQL Server from the settings first.',
        'fetch_err': 'Failed to load data', 'sel_t': 'Select a record',
        'sel_m': 'Please select a row in the table first.', 'err': 'Error',
        'denied_t': 'Access denied', 'denied_m': 'You do not have access to this section.',
        'form_title': 'Record Form', 'form_head': 'Record Details', 'save': 'Save',
        'save_err': 'Save failed', 'pk_err': 'Could not detect the primary key of this table.',
        'required': 'Required field', 'req_err': 'These fields are required:',
        'del_t': 'Confirm delete', 'del_m': 'Delete this record?',
        'del_fk': 'This record is used by other tables and cannot be deleted.', 'del_err': 'Delete failed',
        'del_self': 'You cannot delete the account you are currently signed in with.',
        'conn_win': 'SQL Server Connection', 'conn_head': 'Database Connection Settings',
        'f_server': 'Server', 'f_database': 'Database', 'f_driver': 'ODBC Driver',
        'f_user': 'Username', 'f_pass': 'Password', 'win_auth': 'Use Windows Authentication',
        'connect': 'Connect', 'conn_ok_t': 'Connected', 'conn_ok_m': 'Connection to the database was successful.',
        'conn_fail': 'Connection failed', 'need_conn': 'Please connect to the database first.',
        'login_sub': 'Sign in to the Hospital Management System', 'login_user': 'Username',
        'login_pass': 'Password', 'show_pass': 'Show password', 'login_btn': 'Sign in',
        'login_empty': 'Enter username and password.', 'login_bad': 'Wrong username or password.',
        'login_err': 'Login error: ', 'yes': 'Yes', 'no': 'No',
        'help_text': ('1) In SSMS run hospital_full.sql completely (it creates HOSPITAL_DB).\n'
                      '2) In settings, enter Server, Database and password.\n'
                      '3) Sign in with your username and password.\n'
                      '4) Open a table from the side menu; use "Full Patient File" to see everything about a patient.\n'
                      '5) Use "Switch user" to sign in with another account.\n'
                      '6) Press the فارسی button to switch language.\n\n'
                      'Note: Identity fields are handled automatically; fields marked * are required.'),
        'tables': {'Patients': 'Patients', 'Admissions': 'Admissions', 'DoctorOrders': 'Doctor Orders',
                   'Surgeries': 'Surgeries', 'MedicalHistory': 'Medical History',
                   'EmergencyContacts': 'Emergency Contacts', 'Appointments': 'Appointments',
                   'Treatments': 'Treatments', 'Prescriptions': 'Prescriptions', 'LabTests': 'Lab Tests',
                   'Medications': 'Medications', 'Insurance': 'Insurance', 'Bills': 'Bills',
                   'Payroll': 'Payroll', 'Departments': 'Departments', 'Rooms': 'Rooms', 'Doctors': 'Doctors',
                   'Nurses': 'Nurses', 'Staff': 'Staff', 'Users': 'Users'},
    },
}


def pick_driver(preferred='ODBC Driver 17 for SQL Server'):
    try:
        installed = pyodbc.drivers()
    except Exception:
        return preferred
    if preferred in installed:
        return preferred
    for name in ('ODBC Driver 18 for SQL Server', 'ODBC Driver 17 for SQL Server',
                 'ODBC Driver 13 for SQL Server', 'SQL Server Native Client 11.0', 'SQL Server'):
        if name in installed:
            return name
    return preferred


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(data):
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


class DB:
    def __init__(self):
        s = load_settings()
        self.server = s.get('server', 'Mahan-PC\\SQLSERVER')
        self.database = s.get('database', 'HOSPITAL_DB')
        self.driver = s.get('driver') or pick_driver()
        self.username = s.get('username', 'Amirreza')
        self.trusted = bool(s.get('trusted', False))
        self.conn = None

    def connect(self, server=None, database=None, driver=None, trusted=False, username='', password=''):
        if server: self.server = server
        if database: self.database = database
        if driver: self.driver = driver
        if username: self.username = username
        self.trusted = trusted
        if trusted:
            cs = (f'DRIVER={{{self.driver}}};SERVER={self.server};DATABASE={self.database};'
                  f'Trusted_Connection=yes;Encrypt=no;TrustServerCertificate=yes;')
        else:
            cs = (f'DRIVER={{{self.driver}}};SERVER={self.server};DATABASE={self.database};'
                  f'UID={username};PWD={password};Encrypt=no;TrustServerCertificate=yes;')
        self.conn = pyodbc.connect(cs, timeout=5)
        save_settings({'server': self.server, 'database': self.database, 'driver': self.driver,
                       'username': self.username, 'trusted': self.trusted})
        return self.conn

    def query(self, sql, params=()):
        if self.conn is None:
            raise RuntimeError('No database connection')
        cur = self.conn.cursor()
        try:
            cur.execute(sql, params)
            if cur.description:
                cols = [d[0] for d in cur.description]
                return cols, [tuple(r) for r in cur.fetchall()]
            self.conn.commit()
            return [], []
        except Exception:
            try: self.conn.rollback()
            except Exception: pass
            raise

    def scalar(self, sql, params=()):
        try:
            return self.query(sql, params)[1][0][0]
        except Exception:
            return '—'


# ====================================================================== پرونده کامل بیمار
PT = {
    'fa': {
        'title': 'پرونده کامل بیمار', 'search_ph': 'جستجوی نام یا کد ملی...',
        'patients': 'فهرست بیماران', 'pick': 'یک بیمار را از فهرست انتخاب کنید.',
        'empty': 'موردی ثبت نشده است.', 'age': 'سن', 'years': 'سال', 'blood': 'گروه خون',
        'status': 'آخرین وضعیت بستری', 'debt': 'مانده حساب', 'none_adm': 'بدون سابقه بستری',
        'tab_personal': 'اطلاعات شخصی', 'tab_stay': 'پذیرش و بستری', 'tab_care': 'درمان و آزمایش',
        'tab_rx': 'نسخه و دارو', 'tab_fin': 'بیمه و صورتحساب',
        'info': 'مشخصات بیمار', 'name_col': 'نام و نام خانوادگی', 'nid_col': 'کد ملی',
        'f_nid': 'کد ملی', 'f_name': 'نام و نام خانوادگی', 'f_father': 'نام پدر', 'f_birth': 'تاریخ تولد',
        'f_age': 'سن', 'f_gender': 'جنسیت', 'f_blood': 'گروه خون', 'f_phone': 'تلفن', 'f_email': 'ایمیل',
        'f_addr': 'نشانی منزل', 'f_reg': 'تاریخ ثبت‌نام',
    },
    'en': {
        'title': 'Full Patient File', 'search_ph': 'Search name or national ID...',
        'patients': 'Patients', 'pick': 'Select a patient from the list.',
        'empty': 'No records.', 'age': 'Age', 'years': 'yrs', 'blood': 'Blood type',
        'status': 'Latest admission status', 'debt': 'Balance due', 'none_adm': 'No admissions',
        'tab_personal': 'Personal Info', 'tab_stay': 'Admission & Stay', 'tab_care': 'Treatment & Lab',
        'tab_rx': 'Prescriptions', 'tab_fin': 'Insurance & Bills',
        'info': 'Patient details', 'name_col': 'Full name', 'nid_col': 'National ID',
        'f_nid': 'National ID', 'f_name': 'Full name', 'f_father': "Father's name", 'f_birth': 'Birth date',
        'f_age': 'Age', 'f_gender': 'Gender', 'f_blood': 'Blood type', 'f_phone': 'Phone', 'f_email': 'Email',
        'f_addr': 'Home address', 'f_reg': 'Registration date',
    },
}

# (تب, جدول برای بررسی دسترسی, عنوان, SQL, تعداد پارامتر, هدر ستون‌ها)
SECTIONS = [
    ('personal', 'MedicalHistory', ('سوابق پزشکی', 'Medical history'),
     "SELECT allergies, pre_conditions FROM dbo.MedicalHistory WHERE patient_id=?", 1,
     [('آلرژی‌ها', 'Allergies'), ('بیماری‌های زمینه‌ای', 'Pre-existing conditions')]),
    ('personal', 'EmergencyContacts', ('تماس اضطراری', 'Emergency contacts'),
     "SELECT contact_name, relation, phone FROM dbo.EmergencyContacts WHERE patient_id=?", 1,
     [('نام مخاطب', 'Contact'), ('نسبت', 'Relation'), ('تلفن', 'Phone')]),

    ('stay', 'Admissions', ('پذیرش و ترخیص', 'Admissions & discharge'),
     "SELECT a.id, a.admission_date, a.discharge_date, dep.name, r.room_number, "
     "ds.first_name + N' ' + ds.last_name, a.symptoms, a.diagnosis, a.status "
     "FROM dbo.Admissions a JOIN dbo.Departments dep ON dep.id = a.dept_id "
     "LEFT JOIN dbo.Rooms r ON r.id = a.room_id "
     "LEFT JOIN dbo.Doctors d ON d.id = a.doctor_id LEFT JOIN dbo.Staff ds ON ds.id = d.emp_id "
     "WHERE a.patient_id=? ORDER BY a.admission_date DESC", 1,
     [('شناسه', 'ID'), ('تاریخ پذیرش', 'Admitted'), ('تاریخ ترخیص', 'Discharged'), ('بخش', 'Ward'),
      ('اتاق', 'Room'), ('پزشک معالج', 'Doctor'), ('علائم', 'Symptoms'), ('تشخیص', 'Diagnosis'),
      ('وضعیت', 'Status')]),
    ('stay', 'DoctorOrders', ('دستورات پزشک', 'Doctor orders'),
     "SELECT o.admission_id, o.order_date, ds.first_name + N' ' + ds.last_name, o.order_text, o.status "
     "FROM dbo.DoctorOrders o JOIN dbo.Admissions a ON a.id = o.admission_id "
     "LEFT JOIN dbo.Doctors d ON d.id = o.doctor_id LEFT JOIN dbo.Staff ds ON ds.id = d.emp_id "
     "WHERE a.patient_id=? ORDER BY o.order_date DESC", 1,
     [('پذیرش', 'Admission'), ('تاریخ', 'Date'), ('پزشک', 'Doctor'), ('دستور', 'Order'), ('وضعیت', 'Status')]),
    ('stay', 'Surgeries', ('عمل‌های جراحی', 'Surgeries'),
     "SELECT s.admission_id, s.surgery_name, s.surgery_date, ds.first_name + N' ' + ds.last_name, "
     "s.status, s.notes FROM dbo.Surgeries s JOIN dbo.Admissions a ON a.id = s.admission_id "
     "LEFT JOIN dbo.Doctors d ON d.id = s.surgeon_id LEFT JOIN dbo.Staff ds ON ds.id = d.emp_id "
     "WHERE a.patient_id=? ORDER BY s.surgery_date DESC", 1,
     [('پذیرش', 'Admission'), ('نام عمل', 'Surgery'), ('تاریخ', 'Date'), ('جراح', 'Surgeon'),
      ('وضعیت', 'Status'), ('توضیحات', 'Notes')]),

    ('care', 'Appointments', ('نوبت‌ها و ویزیت‌ها', 'Appointments'),
     "SELECT ap.appointment_date, ap.appointment_time, ds.first_name + N' ' + ds.last_name, "
     "d.specialty, ap.reason_for_visit, ap.status FROM dbo.Appointments ap "
     "JOIN dbo.Doctors d ON d.id = ap.doctor_id JOIN dbo.Staff ds ON ds.id = d.emp_id "
     "WHERE ap.patient_id=? ORDER BY ap.appointment_date DESC", 1,
     [('تاریخ', 'Date'), ('ساعت', 'Time'), ('پزشک', 'Doctor'), ('تخصص', 'Specialty'),
      ('علت مراجعه', 'Reason'), ('وضعیت', 'Status')]),
    ('care', 'Treatments', ('درمان‌ها', 'Treatments'),
     "SELECT t.treatment_date, t.treatment_type, t.description, t.cost FROM dbo.Treatments t "
     "LEFT JOIN dbo.Appointments ap ON ap.id = t.appointment_id "
     "LEFT JOIN dbo.Admissions ad ON ad.id = t.admission_id "
     "WHERE ap.patient_id=? OR ad.patient_id=? ORDER BY t.treatment_date DESC", 2,
     [('تاریخ', 'Date'), ('نوع درمان', 'Type'), ('توضیحات', 'Description'), ('هزینه', 'Cost')]),
    ('care', 'LabTests', ('آزمایش‌ها و پاراکلینیک', 'Lab tests & diagnostics'),
     "SELECT l.test_date, l.test_name, ds.first_name + N' ' + ds.last_name, "
     "tc.first_name + N' ' + tc.last_name, l.result, l.cost FROM dbo.LabTests l "
     "JOIN dbo.Doctors d ON d.id = l.doctor_id JOIN dbo.Staff ds ON ds.id = d.emp_id "
     "LEFT JOIN dbo.Staff tc ON tc.id = l.technician_id "
     "WHERE l.patient_id=? ORDER BY l.test_date DESC", 1,
     [('تاریخ', 'Date'), ('آزمایش', 'Test'), ('پزشک درخواست‌کننده', 'Ordered by'),
      ('تکنسین', 'Technician'), ('نتیجه', 'Result'), ('هزینه', 'Cost')]),

    ('rx', 'Prescriptions', ('نسخه‌ها', 'Prescriptions'),
     "SELECT pr.prescription_date, m.name, pr.dosage, pr.instructions, "
     "ds.first_name + N' ' + ds.last_name FROM dbo.Prescriptions pr "
     "JOIN dbo.Medications m ON m.id = pr.medication_id "
     "JOIN dbo.Doctors d ON d.id = pr.doctor_id JOIN dbo.Staff ds ON ds.id = d.emp_id "
     "WHERE pr.patient_id=? ORDER BY pr.prescription_date DESC", 1,
     [('تاریخ', 'Date'), ('دارو', 'Medication'), ('تعداد', 'Qty'), ('دستور مصرف', 'Instructions'),
      ('پزشک', 'Doctor')]),

    ('fin', 'Insurance', ('بیمه', 'Insurance'),
     "SELECT policy_number, company, plan_name, coverage_percent, co_pay, end_date, "
     "maternity, dental, optical, fraud_flag FROM dbo.Insurance WHERE patient_id=?", 1,
     [('شماره بیمه‌نامه', 'Policy no.'), ('شرکت', 'Company'), ('طرح', 'Plan'), ('درصد پوشش', 'Coverage %'),
      ('سهم بیمار', 'Co-pay'), ('تاریخ پایان', 'Ends'), ('زایمان', 'Maternity'), ('دندان', 'Dental'),
      ('عینک', 'Optical'), ('وضعیت تخلف', 'Fraud flag')]),
    ('fin', 'Bills', ('صورتحساب‌ها', 'Bills'),
     "SELECT id, bill_date, room_cost, test_cost, med_cost, other_charges, total, remaining_balance, "
     "payment_method, payment_status FROM dbo.Bills WHERE patient_id=? ORDER BY bill_date DESC", 1,
     [('شماره', 'No.'), ('تاریخ', 'Date'), ('هزینه اتاق', 'Room'), ('هزینه آزمایش', 'Tests'),
      ('هزینه دارو', 'Meds'), ('سایر', 'Other'), ('جمع کل', 'Total'), ('مانده', 'Remaining'),
      ('روش پرداخت', 'Method'), ('وضعیت پرداخت', 'Status')]),
]
TABS = ['personal', 'stay', 'care', 'rx', 'fin']


def open_patient_profile(app, patient_id=None):
    if not app.db.conn:
        messagebox.showwarning(app.tr('no_conn_t'), app.tr('need_conn'))
        return
    w = getattr(app, '_profile_win', None)
    try:
        if w is not None and w.winfo_exists():
            w.lift(); w.focus()
            return
    except Exception:
        pass
    if patient_id is None and getattr(app, 'active_table', None) == 'Patients':
        try:
            sel = app.tree.selection()
            if sel:
                patient_id = app.rows_cache[int(sel[0])][0]
        except Exception:
            patient_id = None
    app._profile_win = PatientProfile(app, patient_id)


class PatientProfile(ctk.CTkToplevel):
    def __init__(self, app, patient_id=None):
        super().__init__(app)
        self.app = app
        self.t = PT[app.lang]
        self.patients = []
        self.current_id = None
        self.title(self.t['title'])
        self.geometry('1320x820')
        self.minsize(1000, 640)
        self.configure(fg_color=BG)

        list_col, detail_col = (1, 0) if app.rtl else (0, 1)
        self.grid_columnconfigure(list_col, weight=0)
        self.grid_columnconfigure(detail_col, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.build_list(list_col)
        self.detail = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.detail.grid(row=0, column=detail_col, sticky='nsew', padx=14, pady=14)
        self.load_patients()
        self.show_placeholder()
        if patient_id is not None:
            self.select_patient(patient_id)
        self.after(250, self.lift)

    def build_list(self, col):
        a = self.app.anc
        side = ctk.CTkFrame(self, width=330, fg_color='#0D1729', corner_radius=0)
        side.grid(row=0, column=col, sticky='nsew')
        side.grid_propagate(False)
        ctk.CTkLabel(side, text='🗂  ' + self.t['patients'], font=ctk.CTkFont(size=17, weight='bold'),
                     text_color=TEXT).pack(anchor=a, padx=16, pady=(18, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace_add('write', lambda *_: self.fill_list())
        ctk.CTkEntry(side, textvariable=self.search_var, placeholder_text=self.t['search_ph'],
                     height=38, justify=self.app.just).pack(fill='x', padx=14, pady=(0, 10))
        frame = ctk.CTkFrame(side, fg_color=PANEL, corner_radius=10)
        frame.pack(fill='both', expand=True, padx=10, pady=(0, 12))
        sc = ttk.Scrollbar(frame, orient='vertical')
        sc.pack(side=self.app.end, fill='y', pady=6)
        self.plist = ttk.Treeview(frame, columns=('name', 'nid'), show='headings', yscrollcommand=sc.set)
        sc.configure(command=self.plist.yview)
        anchor = self.app.anc
        self.plist.heading('name', text=self.t['name_col'], anchor=anchor)
        self.plist.heading('nid', text=self.t['nid_col'], anchor=anchor)
        self.plist.column('name', width=150, anchor=anchor)
        self.plist.column('nid', width=95, anchor=anchor)
        self.plist['displaycolumns'] = ('nid', 'name') if self.app.rtl else ('name', 'nid')
        self.plist.pack(side=self.app.start, fill='both', expand=True, padx=6, pady=6)
        self.plist.bind('<<TreeviewSelect>>', self.on_pick)

    def load_patients(self):
        try:
            _, rows = self.app.db.query(
                "SELECT id, first_name + N' ' + last_name, national_id FROM dbo.Patients ORDER BY id")
            self.patients = rows
        except Exception as e:
            messagebox.showerror(self.app.tr('err'), str(e), parent=self)
            self.patients = []
        self.fill_list()

    def fill_list(self):
        term = self.search_var.get().strip().lower()
        self.plist.delete(*self.plist.get_children())
        for pid, name, nid in self.patients:
            if term and term not in (name or '').lower() and term not in (nid or '').lower():
                continue
            self.plist.insert('', 'end', iid=str(pid), values=(name, nid))
        if self.current_id is not None and self.plist.exists(str(self.current_id)):
            self.plist.selection_set(str(self.current_id))

    def on_pick(self, _e=None):
        sel = self.plist.selection()
        if sel and int(sel[0]) != self.current_id:
            self.load_patient(int(sel[0]))

    def select_patient(self, pid):
        if self.plist.exists(str(pid)):
            self.plist.selection_set(str(pid))
            self.plist.see(str(pid))
        self.load_patient(pid)

    def clear_detail(self):
        for w in self.detail.winfo_children():
            w.destroy()

    def show_placeholder(self):
        self.clear_detail()
        ctk.CTkLabel(self.detail, text=self.t['pick'], text_color=MUTED,
                     font=ctk.CTkFont(size=16)).place(relx=0.5, rely=0.45, anchor='center')

    def val(self, v):
        app = self.app
        if v is None:
            return ''
        if isinstance(v, bool):
            return app.tr('yes') if v else app.tr('no')
        if isinstance(v, Decimal):
            return f'{int(v):,}' if v == v.to_integral() else f'{v:,.2f}'
        return app.val_label(app.fmt('', '', v))

    @staticmethod
    def age_of(bd):
        if not bd:
            return None
        today = datetime.date.today()
        d = bd.date() if isinstance(bd, datetime.datetime) else bd
        return today.year - d.year - ((today.month, today.day) < (d.month, d.day))

    def load_patient(self, pid):
        self.current_id = pid
        app, t = self.app, self.t
        try:
            cols, rows = app.db.query("SELECT * FROM dbo.Patients WHERE id=?", (pid,))
        except Exception as e:
            messagebox.showerror(app.tr('err'), str(e), parent=self)
            return
        if not rows:
            self.show_placeholder()
            return
        p = dict(zip(cols, rows[0]))
        self.clear_detail()
        allowed = app.allowed_tables()
        a = app.anc

        head = ctk.CTkFrame(self.detail, fg_color=PANEL, corner_radius=16)
        head.pack(fill='x', pady=(0, 12))
        age = self.age_of(p.get('birth_date'))
        ctk.CTkLabel(head, text=f"{p['first_name']} {p['last_name']}", font=ctk.CTkFont(size=24, weight='bold'),
                     text_color=TEXT).pack(anchor=a, padx=20, pady=(14, 2))
        chips = [f"{t['f_nid']}: {p['national_id']}"]
        if age is not None:
            chips.append(f"{t['age']}: {age} {t['years']}")
        if p.get('blood_type'):
            chips.append(f"{t['blood']}: {p['blood_type']}")
        if 'Admissions' in allowed:
            st = app.db.scalar("SELECT TOP 1 status FROM dbo.Admissions WHERE patient_id=? "
                               "ORDER BY admission_date DESC", (pid,))
            chips.append(f"{t['status']}: " + (app.val_label(st) if st != '—' else t['none_adm']))
        if 'Bills' in allowed:
            debt = app.db.scalar("SELECT COALESCE(SUM(remaining_balance),0) FROM dbo.Bills WHERE patient_id=?",
                                 (pid,))
            chips.append(f"{t['debt']}: {self.val(debt) if debt != '—' else '—'}")
        ctk.CTkLabel(head, text='   •   '.join(chips), text_color=MUTED,
                     font=ctk.CTkFont(size=13)).pack(anchor=a, padx=20, pady=(0, 14))

        visible = [tab for tab in TABS
                   if tab == 'personal' or any(s[0] == tab and s[1] in allowed for s in SECTIONS)]
        tabs = ctk.CTkTabview(self.detail, fg_color=PANEL, segmented_button_selected_color=ACCENT)
        tabs.pack(fill='both', expand=True)
        for tab in visible:
            frame = tabs.add(t['tab_' + tab])
            scroll = ctk.CTkScrollableFrame(frame, fg_color='transparent')
            scroll.pack(fill='both', expand=True)
            if tab == 'personal':
                self.build_info(scroll, p, age)
            for key, table, title, sql, n, headers in SECTIONS:
                if key == tab and table in allowed:
                    self.build_section(scroll, title, sql, n, headers, pid)
        tabs.set(t['tab_' + visible[0]])

    def build_info(self, parent, p, age):
        app, t = self.app, self.t
        a = app.anc
        ctk.CTkLabel(parent, text=t['info'], font=ctk.CTkFont(size=16, weight='bold'),
                     text_color=TEXT).pack(anchor=a, padx=6, pady=(6, 8))
        grid = ctk.CTkFrame(parent, fg_color=PANEL2, corner_radius=12)
        grid.pack(fill='x', padx=4, pady=(0, 14))
        fields = [
            (t['f_nid'], p.get('national_id')), (t['f_name'], f"{p['first_name']} {p['last_name']}"),
            (t['f_father'], p.get('father_name')), (t['f_birth'], p.get('birth_date')),
            (t['f_age'], f'{age} {t["years"]}' if age is not None else None),
            (t['f_gender'], p.get('gender')), (t['f_blood'], p.get('blood_type')),
            (t['f_phone'], p.get('phone')), (t['f_email'], p.get('email')),
            (t['f_addr'], p.get('address')), (t['f_reg'], p.get('registration_date')),
        ]
        cols = 3
        for c in range(cols):
            grid.grid_columnconfigure(c, weight=1, uniform='info')
        for i, (label, v) in enumerate(fields):
            r, c = divmod(i, cols)
            if app.rtl:
                c = cols - 1 - c
            cell = ctk.CTkFrame(grid, fg_color='transparent')
            cell.grid(row=r, column=c, sticky='ew', padx=14, pady=10)
            ctk.CTkLabel(cell, text=label, text_color=MUTED, font=ctk.CTkFont(size=11)).pack(anchor=a)
            ctk.CTkLabel(cell, text=self.val(v) or '—', text_color=TEXT, wraplength=300,
                         justify=app.just, font=ctk.CTkFont(size=14, weight='bold')).pack(anchor=a)

    def build_section(self, parent, title, sql, nparams, headers, pid):
        app, t = self.app, self.t
        a = app.anc
        idx = 0 if app.rtl else 1
        ctk.CTkLabel(parent, text=title[idx], font=ctk.CTkFont(size=16, weight='bold'),
                     text_color=TEXT).pack(anchor=a, padx=6, pady=(10, 6))
        try:
            _, rows = app.db.query(sql, (pid,) * nparams)
        except Exception as e:
            ctk.CTkLabel(parent, text=f"{app.tr('err')}: {e}", text_color=RED, wraplength=900,
                         justify=app.just).pack(anchor=a, padx=10)
            return
        if not rows:
            ctk.CTkLabel(parent, text=t['empty'], text_color=MUTED).pack(anchor=a, padx=10, pady=(0, 8))
            return
        data = [[self.val(v) for v in r] for r in rows]
        names = [f'c{i}' for i in range(len(headers))]
        box = ctk.CTkFrame(parent, fg_color=PANEL2, corner_radius=10)
        box.pack(fill='x', padx=4, pady=(0, 8))
        tree = ttk.Treeview(box, columns=names, show='headings', height=max(1, min(len(data), 7)))
        anchor = app.anc
        for i, n in enumerate(names):
            longest = max([len(headers[i][idx])] + [len(r[i]) for r in data])
            tree.heading(n, text=headers[i][idx], anchor=anchor)
            tree.column(n, width=max(80, min(longest * 9 + 24, 340)), minwidth=60, anchor=anchor, stretch=True)
        tree['displaycolumns'] = list(reversed(names)) if app.rtl else names
        for r in data:
            tree.insert('', 'end', values=r)
        tree.pack(fill='x', padx=6, pady=6)


# ====================================================================== برنامه اصلی
class HospitalApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.lang = 'fa'
        self.current_user = None
        self.geometry('1440x900')
        self.minsize(1120, 720)
        self.configure(fg_color=BG)
        self.db = DB()
        self.active_table = None
        self.rows_cache = []
        self.columns = []
        self.conn_state = 'disc'
        self.nav_buttons = {}
        self.status = None
        self.top = None
        self._profile_win = None
        self.setup_style()
        self.show_login()
        self.after(400, self.try_connect)

    # ------------------------------------------------------------ helpers
    def report_callback_exception(self, exc, val, tb):
        text = ''.join(traceback.format_exception(exc, val, tb))
        log_error(text)
        try:
            messagebox.showerror('خطای برنامه / Error', f'{val}\n\n(جزئیات در error.log)\n{LOG_FILE}')
        except Exception:
            pass

    @staticmethod
    def setup_style():
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except Exception:
            pass
        style.configure('Treeview', background='#111B2E', foreground='#E5EDF8', fieldbackground='#111B2E',
                        rowheight=34, borderwidth=0, font=('Segoe UI', 10))
        style.configure('Treeview.Heading', background='#20314B', foreground='#E5EDF8',
                        font=('Segoe UI', 10, 'bold'), relief='flat')
        style.map('Treeview', background=[('selected', '#2563EB')])

    def tr(self, key):
        return STR[self.lang][key]

    def tname(self, table):
        return STR[self.lang]['tables'][table]

    def allowed_tables(self):
        if not self.current_user:
            return []
        return ROLE_TABLES.get(self.current_user['role'], [])

    def col_label(self, table, col):
        if self.rtl:
            return LABEL_OVERRIDE.get((table, col)) or COLUMN_NAMES_FA.get(col, col)
        return col.replace('_', ' ').title()

    def val_label(self, v):
        return VALUES_FA.get(v, v) if self.rtl else v

    def fmt(self, table, col, v):
        """نمایش یک مقدار در جدول."""
        if v is None:
            return ''
        if table == 'Users' and col == 'password':
            return '••••••••'
        if isinstance(v, bool):
            return self.tr('yes') if v else self.tr('no')
        if isinstance(v, datetime.datetime):
            if v.hour == 0 and v.minute == 0:
                return v.strftime('%Y-%m-%d')
            return v.strftime('%Y-%m-%d %H:%M')
        if isinstance(v, datetime.time):
            return v.strftime('%H:%M')
        if isinstance(v, Decimal):
            return format(v.normalize(), 'f')
        s = str(v)
        if (table, col) in ENUM_COLS:
            return self.val_label(s)
        return s

    @staticmethod
    def fmt_input(v):
        if v is None:
            return ''
        if isinstance(v, datetime.datetime):
            return v.strftime('%Y-%m-%d %H:%M')
        if isinstance(v, datetime.time):
            return v.strftime('%H:%M')
        if isinstance(v, Decimal):
            return format(v.normalize(), 'f')
        return str(v)

    @property
    def rtl(self): return self.lang == 'fa'
    @property
    def anc(self): return 'e' if self.rtl else 'w'
    @property
    def start(self): return 'right' if self.rtl else 'left'
    @property
    def end(self): return 'left' if self.rtl else 'right'
    @property
    def just(self): return 'right' if self.rtl else 'left'

    def toggle_lang(self):
        self.lang = 'en' if self.lang == 'fa' else 'fa'
        if self.current_user:
            self.build_ui()
        else:
            self.show_login()

    def destroy_profile(self):
        w = getattr(self, '_profile_win', None)
        try:
            if w is not None and w.winfo_exists():
                w.destroy()
        except Exception:
            pass
        self._profile_win = None

    def bring_front(self):
        try:
            self.lift()
            self.attributes('-topmost', True)
            self.after(700, lambda: self.attributes('-topmost', False))
            self.focus_force()
        except Exception:
            pass

    # ------------------------------------------------------------ main layout
    def build_ui(self):
        if not self.current_user:
            self.show_login()
            return
        for w in self.winfo_children():
            w.destroy()
        self.nav_buttons = {}
        self.title(self.tr('window'))
        side_col, main_col = (1, 0) if self.rtl else (0, 1)
        self.grid_columnconfigure(0, weight=0); self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(main_col, weight=1); self.grid_rowconfigure(0, weight=1)
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0, fg_color='#0D1729')
        self.sidebar.grid(row=0, column=side_col, sticky='nsew'); self.sidebar.grid_propagate(False)
        self.main = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.main.grid(row=0, column=main_col, sticky='nsew', padx=22, pady=18)
        self.build_sidebar(); self.build_topbar()
        if self.active_table and self.active_table in self.allowed_tables():
            self.show_table(self.active_table)
        else:
            self.show_dashboard()

    def build_sidebar(self):
        a = self.anc
        ctk.CTkLabel(self.sidebar, text='✚  HOSPITAL OS', font=ctk.CTkFont(size=22, weight='bold'),
                     text_color='#60A5FA').pack(anchor=a, padx=22, pady=(24, 2))
        ctk.CTkLabel(self.sidebar, text=self.tr('console'), font=ctk.CTkFont(size=10, weight='bold'),
                     text_color=MUTED).pack(anchor=a, padx=24, pady=(0, 10))
        if self.current_user:
            role = self.val_label(self.current_user['role'])
            ctk.CTkLabel(self.sidebar, text=f'👤 {self.current_user["username"]}  •  {role}',
                         font=ctk.CTkFont(size=12), text_color=GREEN).pack(anchor=a, padx=24, pady=(0, 10))
        ctk.CTkLabel(self.sidebar, text='v3.0  •  DESKTOP EDITION', text_color='#52627A',
                     font=ctk.CTkFont(size=10)).pack(side='bottom', anchor=a, padx=20, pady=10)

        nav = ctk.CTkScrollableFrame(self.sidebar, fg_color='transparent')
        nav.pack(fill='both', expand=True, padx=2)
        self.nav_button(nav, 'dashboard', '▦', self.tr('dashboard'), self.show_dashboard)
        allowed = self.allowed_tables()
        if 'Patients' in allowed:
            self.nav_button(nav, 'profile', '🗂', self.tr('profile'), lambda: open_patient_profile(self))
        for group_key, tables in GROUPS:
            visible = [t for t in tables if t in allowed]
            if not visible:
                continue
            ctk.CTkLabel(nav, text=self.tr(group_key), text_color='#64748B',
                         font=ctk.CTkFont(size=11, weight='bold')).pack(anchor=a, padx=14, pady=(16, 6))
            for table in visible:
                self.nav_button(nav, table, '◈', self.tname(table), lambda t=table: self.show_table(t))
        ctk.CTkLabel(nav, text=self.tr('settings_section'), text_color='#64748B',
                     font=ctk.CTkFont(size=11, weight='bold')).pack(anchor=a, padx=14, pady=(16, 6))
        self.nav_button(nav, 'conn', '⚙', self.tr('connection'), self.connection_dialog)
        self.nav_button(nav, 'lang', '🌐', self.tr('lang_btn'), self.toggle_lang)
        self.nav_button(nav, 'help', 'ⓘ', self.tr('help'), self.help_dialog)
        self.nav_button(nav, 'switch', '⇄', self.tr('switch_user'), self.logout)
        self.nav_button(nav, 'logout', '⎋', self.tr('logout'), self.logout)
        self.set_active(self.active_table or 'dashboard')

    def nav_button(self, parent, key, icon, label, command):
        text = f'{label}   {icon}' if self.rtl else f'{icon}   {label}'
        b = ctk.CTkButton(parent, text=text, anchor=self.anc, height=40, corner_radius=10,
                          fg_color='transparent', hover_color=PANEL2, text_color=TEXT,
                          font=ctk.CTkFont(size=13), command=command)
        b.pack(fill='x', padx=8, pady=2)
        self.nav_buttons[key] = b

    def set_active(self, key):
        for k, b in self.nav_buttons.items():
            if k in ('conn', 'lang', 'help', 'logout', 'switch', 'profile'):
                continue
            b.configure(fg_color=ACCENT if k == key else 'transparent')

    def build_topbar(self):
        self.top = ctk.CTkFrame(self.main, fg_color='transparent'); self.top.pack(fill='x', pady=(0, 18))
        ctk.CTkLabel(self.top, text=self.tr('title'), font=ctk.CTkFont(size=25, weight='bold'),
                     text_color=TEXT).pack(side=self.start)
        self.status = ctk.CTkLabel(self.top, text='', font=ctk.CTkFont(size=12))
        self.status.pack(side=self.end, padx=12)
        ctk.CTkButton(self.top, text=f'⟳  {self.tr("refresh")}', width=120,
                      command=self.refresh_current).pack(side=self.end)
        ctk.CTkButton(self.top, text=f'⇄  {self.tr("switch_user")}', width=140, fg_color=PANEL2,
                      hover_color='#233754', command=self.logout).pack(side=self.end, padx=8)
        self.update_status()

    def update_status(self):
        try:
            if self.status is None or not self.status.winfo_exists():
                return
            text, color = {'disc': (self.tr('st_disc'), AMBER), 'ok': (self.tr('st_ok'), GREEN),
                           'err': (self.tr('st_err'), RED)}[self.conn_state]
            self.status.configure(text=f'● {text}', text_color=color)
        except Exception:
            pass

    def clear_main(self):
        for w in self.main.winfo_children():
            if w is not self.top:
                w.destroy()

    def try_connect(self):
        if self.db.conn is None:
            self.connection_dialog()

    # ------------------------------------------------------------ password & login
    def hash_password(self, password):
        salt = secrets.token_hex(16)
        hashed = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 310000).hex()
        return f'pbkdf2_sha256$310000${salt}${hashed}'

    def verify_password(self, password, stored):
        if stored.startswith('pbkdf2_sha256$'):
            try:
                _, iterations, salt, old_hash = stored.split('$')
                new_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'),
                                               salt.encode('utf-8'), int(iterations)).hex()
                return hmac.compare_digest(new_hash, old_hash)
            except Exception:
                return False
        return hmac.compare_digest(password, stored)   # سازگاری موقت با رمزهای قدیمی

    def logout(self):
        """تعویض کاربر: اتصال دیتابیس می‌ماند، فقط کاربر عوض می‌شود."""
        self.destroy_profile()
        self.current_user = None
        self.active_table = None
        self.show_login()

    def show_login(self):
        self.destroy_profile()
        self.current_user = None
        self.status = None
        self.top = None
        for widget in self.winfo_children():
            widget.destroy()
        self.title(self.tr('window'))
        self.configure(fg_color=BG)
        just = self.just
        login = ctk.CTkFrame(self, width=430, height=600, fg_color=PANEL, corner_radius=20)
        login.place(relx=0.5, rely=0.5, anchor='center')
        login.pack_propagate(False)
        ctk.CTkLabel(login, text='✚ HOSPITAL OS', font=ctk.CTkFont(size=27, weight='bold'),
                     text_color='#60A5FA').pack(pady=(36, 8))
        ctk.CTkLabel(login, text=self.tr('login_sub'), text_color=MUTED,
                     font=ctk.CTkFont(size=14)).pack(pady=(0, 22))
        username = ctk.CTkEntry(login, width=320, height=45, placeholder_text=self.tr('login_user'), justify=just)
        username.pack(pady=10)
        password = ctk.CTkEntry(login, width=320, height=45, placeholder_text=self.tr('login_pass'),
                                show='*', justify=just)
        password.pack(pady=10)
        show_pass = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(login, text=self.tr('show_pass'), variable=show_pass,
                        command=lambda: password.configure(show='' if show_pass.get() else '*')).pack(pady=8)
        error = ctk.CTkLabel(login, text='', text_color=RED, wraplength=340)
        error.pack(pady=5)

        def do_login():
            try:
                if not self.db.conn:
                    error.configure(text=self.tr('need_conn')); return
                user = username.get().strip()
                pwd = password.get()
                if not user or not pwd:
                    error.configure(text=self.tr('login_empty')); return
                _, rows = self.db.query("SELECT id, username, [password], role FROM dbo.Users WHERE username=?",
                                        (user,))
                if not rows:
                    error.configure(text=self.tr('login_bad')); return
                uid, uname, stored, role = rows[0]
                if not self.verify_password(pwd, stored):
                    error.configure(text=self.tr('login_bad')); return
                if not stored.startswith('pbkdf2_sha256$'):     # ارتقای خودکار رمز قدیمی
                    self.db.query("UPDATE dbo.Users SET [password]=? WHERE id=?", (self.hash_password(pwd), uid))
                self.current_user = {'id': uid, 'username': uname, 'role': role}
                self.active_table = None
                self.build_ui()
            except Exception as e:
                error.configure(text=self.tr('login_err') + str(e))

        ctk.CTkButton(login, text=self.tr('login_btn'), width=320, height=45, command=do_login).pack(pady=14)
        row = ctk.CTkFrame(login, fg_color='transparent'); row.pack(pady=4)
        ctk.CTkButton(row, text=f'🌐 {self.tr("lang_btn")}', width=120, fg_color=PANEL2,
                      hover_color='#233754', command=self.toggle_lang).pack(side='left', padx=4)
        ctk.CTkButton(row, text=f'⚙ {self.tr("connection")}', width=190, fg_color=PANEL2,
                      hover_color='#233754', command=self.connection_dialog).pack(side='left', padx=4)
        ctk.CTkLabel(login, text=('● ' + (self.tr('st_ok') if self.db.conn else self.tr('st_disc'))),
                     text_color=GREEN if self.db.conn else AMBER, font=ctk.CTkFont(size=12)).pack(pady=(10, 0))
        password.bind('<Return>', lambda e: do_login())
        username.bind('<Return>', lambda e: password.focus())
        username.focus()

    # ------------------------------------------------------------ dashboard
    def show_dashboard(self):
        self.active_table = None; self.clear_main(); self.set_active('dashboard')
        a = self.anc
        ctk.CTkLabel(self.main, text=self.tr('dash_title'), font=ctk.CTkFont(size=22, weight='bold'),
                     text_color=TEXT).pack(anchor=a, pady=(0, 4))
        ctk.CTkLabel(self.main, text=self.tr('dash_sub'), font=ctk.CTkFont(size=12),
                     text_color=MUTED).pack(anchor=a, pady=(0, 20))
        stats = ctk.CTkFrame(self.main, fg_color='transparent'); stats.pack(fill='x')
        stats.grid_columnconfigure((0, 1, 2, 3), weight=1)
        cards = [('c_patients', 'SELECT COUNT(*) FROM dbo.Patients', '♙', '#3B82F6'),
                 ('c_doctors', 'SELECT COUNT(*) FROM dbo.Doctors', '⚕', '#8B5CF6'),
                 ('c_admitted', "SELECT COUNT(*) FROM dbo.Admissions WHERE status='Admitted'", '🛏', '#06B6D4'),
                 ('c_scheduled', "SELECT COUNT(*) FROM dbo.Appointments WHERE status='Scheduled'", '▦', '#22C55E')]
        for i, (label_key, sql, ico, color) in enumerate(cards):
            col = 3 - i if self.rtl else i
            card = ctk.CTkFrame(stats, fg_color=PANEL, corner_radius=16, height=122)
            card.grid(row=0, column=col, padx=6, sticky='ew'); card.grid_propagate(False)
            ctk.CTkLabel(card, text=ico, font=ctk.CTkFont(size=25), text_color=color).pack(anchor=a, padx=16, pady=(12, 0))
            val = self.db.scalar(sql) if (self.db.conn and self.current_user) else '—'
            ctk.CTkLabel(card, text=str(val), font=ctk.CTkFont(size=27, weight='bold'),
                         text_color=TEXT).pack(anchor=a, padx=16)
            ctk.CTkLabel(card, text=self.tr(label_key), font=ctk.CTkFont(size=12), text_color=MUTED).pack(anchor=a, padx=16)

        lower = ctk.CTkFrame(self.main, fg_color='transparent'); lower.pack(fill='both', expand=True, pady=18)
        lower.grid_columnconfigure((0, 1), weight=1); lower.grid_rowconfigure(0, weight=1)
        qcol, scol = (1, 0) if self.rtl else (0, 1)
        panel = ctk.CTkFrame(lower, fg_color=PANEL, corner_radius=16)
        panel.grid(row=0, column=qcol, sticky='nsew', padx=(8, 0) if self.rtl else (0, 8))
        ctk.CTkLabel(panel, text=self.tr('quick'), font=ctk.CTkFont(size=17, weight='bold')).pack(anchor=a, padx=20, pady=18)
        for table in ('Patients', 'Admissions', 'Appointments', 'Prescriptions'):
            if table not in self.allowed_tables():
                continue
            label = f'{self.tr("manage")} {self.tname(table)}'
            text = f'←   {label}' if self.rtl else f'{label}   →'
            ctk.CTkButton(panel, text=text, anchor=a, height=46, fg_color=PANEL2, hover_color='#233754',
                          command=lambda t=table: self.show_table(t)).pack(fill='x', padx=18, pady=6)
        panel2 = ctk.CTkFrame(lower, fg_color=PANEL, corner_radius=16)
        panel2.grid(row=0, column=scol, sticky='nsew', padx=(0, 8) if self.rtl else (8, 0))
        ctk.CTkLabel(panel2, text=self.tr('sys_status'), font=ctk.CTkFont(size=17, weight='bold')).pack(anchor=a, padx=20, pady=18)
        info = (self.tr('db_conn') + '\n'
                + (f'{self.db.server}  /  {self.db.database}' if self.db.conn else self.tr('db_hint'))
                + '\n\n' + self.tr('disclaimer'))
        ctk.CTkLabel(panel2, text=info, justify=self.just, wraplength=430, text_color=MUTED,
                     font=ctk.CTkFont(size=13)).pack(anchor=a, padx=20, pady=8)

    # ------------------------------------------------------------ table view
    def show_table(self, table):
        if table not in self.allowed_tables():
            messagebox.showwarning(self.tr('denied_t'), self.tr('denied_m')); return
        self.active_table = table; self.clear_main(); self.set_active(table)
        head = ctk.CTkFrame(self.main, fg_color='transparent'); head.pack(fill='x', pady=(0, 14))
        ctk.CTkLabel(head, text=self.tname(table), font=ctk.CTkFont(size=23, weight='bold')).pack(side=self.start)
        plus = f'{self.tr("add")}  +' if self.rtl else f'+  {self.tr("add")}'
        ctk.CTkButton(head, text=self.tr('delete'), width=120, fg_color='#7F1D1D', hover_color='#991B1B',
                      command=self.delete_record).pack(side=self.end, padx=5)
        ctk.CTkButton(head, text=f'✎ {self.tr("edit")}', width=140, fg_color=PANEL2,
                      command=self.edit_record).pack(side=self.end, padx=5)
        ctk.CTkButton(head, text=plus, width=140, command=self.add_record).pack(side=self.end, padx=5)
        if table == 'Patients':
            ctk.CTkButton(head, text=f'🗂 {self.tr("profile")}', width=170, fg_color='#0E7490',
                          hover_color='#155E75', command=lambda: open_patient_profile(self)).pack(side=self.end, padx=5)

        bar = ctk.CTkFrame(self.main, fg_color=PANEL, corner_radius=12); bar.pack(fill='x', pady=(0, 12))
        self.search_var = tk.StringVar()
        ent = ctk.CTkEntry(bar, textvariable=self.search_var, placeholder_text=self.tr('search_ph'),
                           width=330, height=38, justify=self.just)
        ent.pack(side=self.start, padx=12, pady=10)
        ent.bind('<Return>', lambda e: self.load_table())
        ctk.CTkButton(bar, text=self.tr('search'), width=90, command=self.load_table).pack(side=self.start, pady=10)

        self.table_frame = ctk.CTkFrame(self.main, fg_color=PANEL, corner_radius=14)
        self.table_frame.pack(fill='both', expand=True)
        scroll = ttk.Scrollbar(self.table_frame, orient='vertical')
        scroll.pack(side=self.end, fill='y', pady=10)
        self.tree = ttk.Treeview(self.table_frame, show='headings', yscrollcommand=scroll.set)
        self.tree.pack(side=self.start, fill='both', expand=True, padx=10, pady=10)
        scroll.configure(command=self.tree.yview)
        self.load_table()

    def load_table(self):
        if not self.db.conn:
            messagebox.showwarning(self.tr('no_conn_t'), self.tr('no_conn_m')); return
        t = self.active_table
        try:
            cols, rows = self.db.query(f'SELECT TOP 500 * FROM dbo.[{t}] ORDER BY 1')
            self.columns = cols
            disp = [[self.fmt(t, c, v) for c, v in zip(cols, r)] for r in rows]
            term = self.search_var.get().strip().lower()
            if term:
                keep = [i for i, d in enumerate(disp) if any(term in x.lower() for x in d)]
                rows = [rows[i] for i in keep]
                disp = [disp[i] for i in keep]
            self.rows_cache = rows            # مقدارهای خام (برای ویرایش و حذف)
            self.tree.delete(*self.tree.get_children())
            self.tree['columns'] = cols
            self.tree['displaycolumns'] = list(reversed(cols)) if self.rtl else list(cols)
            anchor = 'e' if self.rtl else 'w'
            for c in cols:
                width = 70 if c == 'id' else 160
                self.tree.heading(c, text=self.col_label(t, c), anchor=anchor)
                self.tree.column(c, width=width, minwidth=60, anchor=anchor)
            for i, d in enumerate(disp):
                self.tree.insert('', 'end', iid=str(i), values=d)
        except Exception as e:
            messagebox.showerror(self.tr('fetch_err'), str(e))

    def selected_row(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(self.tr('sel_t'), self.tr('sel_m')); return None
        raw = self.rows_cache[int(sel[0])]
        return dict(zip(self.columns, raw))

    # ------------------------------------------------------------ schema helpers
    def get_schema(self):
        _, rows = self.db.query(
            "SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_DEFAULT, "
            "COLUMNPROPERTY(OBJECT_ID(TABLE_SCHEMA+'.'+TABLE_NAME), COLUMN_NAME, 'IsIdentity') AS IsIdentity "
            "FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA='dbo' AND TABLE_NAME=? ORDER BY ORDINAL_POSITION",
            (self.active_table,))
        return rows

    def get_pk(self):
        _, rows = self.db.query(
            "SELECT c.COLUMN_NAME FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc "
            "JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE c ON tc.CONSTRAINT_NAME=c.CONSTRAINT_NAME "
            "AND tc.TABLE_SCHEMA=c.TABLE_SCHEMA WHERE tc.CONSTRAINT_TYPE='PRIMARY KEY' "
            "AND tc.TABLE_SCHEMA='dbo' AND tc.TABLE_NAME=?", (self.active_table,))
        return rows[0][0] if rows else None

    @staticmethod
    def _default_value(default):
        if default is None:
            return None
        return str(default).strip('()').strip("'")

    # ------------------------------------------------------------ add / edit / delete
    def record_dialog(self, initial=None):
        if not self.db.conn:
            messagebox.showwarning(self.tr('no_conn_t'), self.tr('need_conn')); return
        table = self.active_table
        try:
            schema = self.get_schema(); pk = self.get_pk()
        except Exception as e:
            messagebox.showerror(self.tr('err'), str(e)); return
        a = self.anc
        win = ctk.CTkToplevel(self); win.title(self.tr('form_title')); win.geometry('600x760'); win.configure(fg_color=BG)
        win.transient(self); win.after(150, win.grab_set)
        ctk.CTkLabel(win, text=f'{self.tr("form_head")} - {self.tname(table)}',
                     font=ctk.CTkFont(size=20, weight='bold')).pack(anchor=a, padx=24, pady=16)
        scroll = ctk.CTkScrollableFrame(win, fg_color=PANEL); scroll.pack(fill='both', expand=True, padx=18, pady=8)
        fields = {}      # name -> (kind, widget, mapping, typ, default, required)

        for name, typ, nullable, default, isid in schema:
            if isid:
                continue
            if initial is not None and name == pk:
                continue
            required = (nullable == 'NO' and default is None)
            hint = TYPE_HINT_FA.get(typ, typ) if self.rtl else typ
            label = self.col_label(table, name) + (' *' if required else '')
            ctk.CTkLabel(scroll, text=f'{label}  •  {hint}', text_color=MUTED, anchor=a,
                         justify=self.just).pack(anchor=a, padx=10, pady=(10, 2), fill='x')
            cur = initial.get(name) if initial is not None else None
            dflt = self._default_value(default)

            if (table, name) in ENUM_COLS:
                mapping = {self.val_label(v): v for v in ENUM_COLS[(table, name)]}
                labels = list(mapping.keys())
                if not required and nullable == 'YES':
                    mapping[NONE_LABEL] = None; labels = [NONE_LABEL] + labels
                start = self.val_label(cur) if cur is not None else (
                    self.val_label(dflt) if dflt in ENUM_COLS[(table, name)] else labels[0])
                w = ctk.CTkOptionMenu(scroll, values=labels, width=400, anchor=a, dynamic_resizing=False)
                w.set(start)
                w.pack(fill='x', padx=10, pady=5)
                fields[name] = ('menu', w, mapping, typ, default, required)

            elif typ == 'bit':
                mapping = {self.tr('yes'): 1, self.tr('no'): 0}
                if cur is not None:
                    start = self.tr('yes') if cur else self.tr('no')
                else:
                    start = self.tr('yes') if dflt in ('1', 'True') else self.tr('no')
                w = ctk.CTkOptionMenu(scroll, values=list(mapping.keys()), width=400, anchor=a,
                                      dynamic_resizing=False)
                w.set(start)
                w.pack(fill='x', padx=10, pady=5)
                fields[name] = ('menu', w, mapping, typ, default, required)

            elif name in FK_LOOKUP:
                try:
                    options = self.db.query(FK_LOOKUP[name])[1]
                except Exception:
                    options = []
                mapping = {f'{i}  |  {lbl}': i for i, lbl in options}
                labels = list(mapping.keys())
                if nullable == 'YES':
                    mapping[NONE_LABEL] = None; labels = [NONE_LABEL] + labels
                start = labels[0] if labels else NONE_LABEL
                if cur is not None:
                    for lb, i in mapping.items():
                        if i == cur:
                            start = lb; break
                if not labels:
                    labels = [NONE_LABEL]; mapping[NONE_LABEL] = None
                w = ctk.CTkOptionMenu(scroll, values=labels, width=400, anchor=a, dynamic_resizing=False)
                w.set(start)
                w.pack(fill='x', padx=10, pady=5)
                fields[name] = ('menu', w, mapping, typ, default, required)

            else:
                entry = ctk.CTkEntry(scroll, height=38, justify=self.just,
                                     show='*' if (table == 'Users' and name == 'password') else '')
                if cur is not None:
                    entry.insert(0, self.fmt_input(cur))
                entry.pack(fill='x', padx=10, pady=5)
                fields[name] = ('text', entry, None, typ, default, required)

        def collect():
            names, values, missing = [], [], []
            for n, (kind, w, mapping, typ, default, required) in fields.items():
                if kind == 'menu':
                    val = mapping.get(w.get())
                else:
                    val = w.get().strip() or None
                    if val is not None and typ in NUMERIC_TYPES:
                        val = val.translate(DIGITS)
                    if table == 'Users' and n == 'password' and val and not val.startswith('pbkdf2_sha256$'):
                        val = self.hash_password(val)
                if val is None and required:
                    missing.append(self.col_label(table, n))
                names.append(n); values.append(val)
            return names, values, missing

        def save():
            try:
                names, values, missing = collect()
                if missing:
                    messagebox.showwarning(self.tr('required'), self.tr('req_err') + '\n- ' + '\n- '.join(missing),
                                           parent=win)
                    return
                if initial is None:
                    pairs = [(n, v) for n, v in zip(names, values)
                             if not (v is None and fields[n][4] is not None)]   # ستون پیش‌فرض‌دار خالی = پیش‌فرض
                    cols_sql = ','.join(f'[{n}]' for n, _ in pairs)
                    marks = ','.join('?' for _ in pairs)
                    self.db.query(f"INSERT INTO dbo.[{table}] ({cols_sql}) VALUES ({marks})", [v for _, v in pairs])
                else:
                    if not pk:
                        raise Exception(self.tr('pk_err'))
                    set_sql = ','.join(f'[{n}]=?' for n in names)
                    self.db.query(f"UPDATE dbo.[{table}] SET {set_sql} WHERE [{pk}]=?", values + [initial.get(pk)])
                win.destroy(); self.load_table()
            except Exception as e:
                messagebox.showerror(self.tr('save_err'), str(e), parent=win)

        ctk.CTkButton(win, text=self.tr('save'), height=44, command=save).pack(fill='x', padx=22, pady=16)

    def add_record(self):
        self.record_dialog()

    def edit_record(self):
        row = self.selected_row()
        if row:
            self.record_dialog(row)

    def delete_record(self):
        row = self.selected_row()
        if not row:
            return
        if self.active_table == 'Users' and self.current_user and row.get('id') == self.current_user['id']:
            messagebox.showwarning(self.tr('del_err'), self.tr('del_self')); return
        if not messagebox.askyesno(self.tr('del_t'), self.tr('del_m')):
            return
        try:
            pk = self.get_pk()
            if not pk:
                raise Exception(self.tr('pk_err'))
            self.db.query(f"DELETE FROM dbo.[{self.active_table}] WHERE [{pk}]=?", (row[pk],))
            self.load_table()
        except Exception as e:
            msg = str(e)
            if 'REFERENCE constraint' in msg or '547' in msg:
                msg = self.tr('del_fk')
            messagebox.showerror(self.tr('del_err'), msg)

    def refresh_current(self):
        if self.active_table is None:
            self.show_dashboard()
        else:
            self.load_table()

    # ------------------------------------------------------------ connection dialog
    def connection_dialog(self):
        a = self.anc
        win = ctk.CTkToplevel(self); win.title(self.tr('conn_win')); win.geometry('520x620')
        win.configure(fg_color=BG); win.transient(self); win.after(150, win.grab_set)
        win.after(250, win.lift)
        ctk.CTkLabel(win, text=self.tr('conn_head'), font=ctk.CTkFont(size=21, weight='bold')).pack(anchor=a, padx=24, pady=20)
        fields = {}
        defaults = [('Server', 'f_server', self.db.server), ('Database', 'f_database', self.db.database),
                    ('ODBC Driver', 'f_driver', self.db.driver), ('Username', 'f_user', self.db.username),
                    ('Password', 'f_pass', '')]
        for k, label_key, v in defaults:
            ctk.CTkLabel(win, text=self.tr(label_key), text_color=MUTED).pack(anchor=a, padx=28, pady=(8, 2))
            e = ctk.CTkEntry(win, width=460, justify='left', show='•' if k == 'Password' else '')
            e.pack(padx=25); e.insert(0, v); fields[k] = e
        trusted = tk.BooleanVar(value=self.db.trusted)
        ctk.CTkCheckBox(win, text=self.tr('win_auth'), variable=trusted).pack(anchor=a, padx=28, pady=14)

        def go():
            old = self.db.conn
            try:
                self.db.conn = None
                self.db.connect(fields['Server'].get().strip(), fields['Database'].get().strip(),
                                fields['ODBC Driver'].get().strip(), trusted.get(),
                                fields['Username'].get().strip(), fields['Password'].get())
            except Exception as e:
                self.db.conn = old
                self.conn_state = 'ok' if old is not None else 'err'
                self.update_status()
                messagebox.showerror(self.tr('conn_fail'), str(e), parent=win)
                return
            if old is not None:
                try: old.close()
                except Exception: pass
            self.conn_state = 'ok'
            win.destroy()
            if self.current_user:       # کاربر وارد شده است؛ فقط صفحه را تازه کن
                self.build_ui()
            else:
                self.show_login()
            messagebox.showinfo(self.tr('conn_ok_t'), self.tr('conn_ok_m'))

        ctk.CTkButton(win, text=self.tr('connect'), height=44, command=go).pack(fill='x', padx=25, pady=20)

    def help_dialog(self):
        messagebox.showinfo(self.tr('help'), self.tr('help_text'))


def main():
    try:
        app = HospitalApp()
        app.after(150, app.bring_front)
        app.mainloop()
    except Exception:
        fatal('خطا در اجرای برنامه', traceback.format_exc())
        raise SystemExit(1)


if __name__ == '__main__':
    main()
