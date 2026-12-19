# 🏥 Hospital Management System | سامانه مدیریت بیمارستان

Desktop hospital management system built with **Python**, **CustomTkinter** and **Microsoft SQL Server**.
Bilingual interface (Persian RTL / English), role-based access control and a complete patient file.

برنامه‌ی دسکتاپ مدیریت بیمارستان با پایتون، CustomTkinter و SQL Server؛ رابط دوزبانه (فارسی راست‌به‌چپ / انگلیسی)، سطح دسترسی بر اساس نقش و پرونده‌ی کامل بیمار.

> ⚠️ This is a university/educational project. Review security, access control and backups before any real-world use.
> این پروژه آموزشی است؛ پیش از استفاده‌ی واقعی، امنیت و پشتیبان‌گیری باید تکمیل شود.

## ✨ Features | امکانات

- ورود با نام کاربری و رمز (هش‌شده با PBKDF2-SHA256) و **تعویض سریع کاربر**
- مدیریت ۲۰ جدول: بیماران، پذیرش، دستورات پزشک، جراحی، نوبت‌ها، درمان، نسخه، آزمایش، دارو، بیمه، صورتحساب، حقوق، بخش‌ها، اتاق‌ها، پزشکان، پرستاران، کارکنان، کاربران
- افزودن / ویرایش / حذف / جستجو با فرم‌های هوشمند (لیست انتخابی برای کلیدهای خارجی و مقادیر ثابت)
- **پرونده کامل بیمار:** مشخصات شخصی، سن، نشانی، تماس اضطراری، سوابق پزشکی، پذیرش تا ترخیص، بخش و اتاق، پزشک معالج، عمل‌ها، آزمایش‌ها، نسخه‌ها، بیمه و صورتحساب
- هر کاربر فقط بخش‌هایی را می‌بیند که نقشش اجازه دارد
- تغییر زبان فارسی ⇄ English، تم تیره، داشبورد آماری

## 👥 Roles | نقش‌ها

| Role | دسترسی |
|---|---|
| Admin | همه‌ی بخش‌ها، از جمله مالی و کاربران |
| Doctor | بخش‌های درمانی و بالینی (بدون بیمه و صورتحساب) |
| Nurse | بیماران، پذیرش، دستورات، دارو، آزمایش |
| Receptionist | بیماران، پذیرش، نوبت، بیمه، صورتحساب |

## 🚀 Setup | راه‌اندازی

1. **پایگاه داده:** فایل `hospital_full.sql` را در SSMS کامل اجرا کنید (دیتابیس `HOSPITAL_DB` با داده‌ی نمونه ساخته می‌شود).
2. **پیش‌نیازها:** Python 3.10+ و [ODBC Driver for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server)
   ```
   pip install customtkinter pyodbc
   ```
3. **اجرا:**
   ```
   python hospital_app.py
   ```
4. در پنجره‌ی اتصال، Server / Database / Password را وارد کنید (یا Windows Authentication).

### کاربران نمونه (فقط برای تست — حتماً عوض کنید)

| Username | Password | Role |
|---|---|---|
| admin1 | admin123 | Admin |
| dr_amini | doctor123 | Doctor |
| nurse1 | nurse123 | Nurse |
| reception1 | reception123 | Receptionist |

## 📦 Build .exe (Windows)

فایل `build_exe.bat` را اجرا کنید؛ خروجی `HospitalOS.exe` ساخته می‌شود. یا دستی:
```
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name HospitalOS --collect-all customtkinter hospital_app.py
```

## 🗂 Structure | ساختار

```
hospital_app.py     # برنامه (رابط، دسترسی‌ها، پرونده کامل بیمار)
hospital_full.sql   # ساخت دیتابیس، داده‌ی نمونه، View و گزارش‌ها
build_exe.bat       # ساخت فایل اجرایی
```

## 📝 Notes

- تنظیمات اتصال (بدون رمز) در `settings.json` و خطاها در `error.log` کنار برنامه ذخیره می‌شوند.
- دیتابیس رادیولوژی/تصویربرداری جدا ندارد؛ فعلاً در بخش آزمایش‌ها ثبت می‌شود.

## 📄 License

MIT

## 🗂 Structure | ساختار

```
run.py                      # نقطه‌ی ورود + بررسی پکیج‌ها
requirements.txt
hospital_full.sql           # ساخت دیتابیس، داده‌ی نمونه، View و گزارش‌ها
build_exe.bat               # ساخت فایل اجرایی
hospital/
├── main.py                 # ساخت و اجرای پنجره‌ی اصلی
├── core/                   # منطق مستقل از UI و دیتابیس
│   ├── config.py           # مسیرها و settings.json
│   ├── logging_utils.py    # error.log و fatal()
│   ├── security.py         # هش و بررسی رمز (PBKDF2-SHA256)
│   └── permissions.py      # گروه‌بندی منو و دسترسی نقش‌ها
├── data/                   # لایه‌ی دیتابیس
│   ├── connection.py       # اتصال SQL Server (pyodbc)
│   └── schema_meta.py      # مقادیر ثابت، کلیدهای خارجی، نوع ستون‌ها
├── i18n/                   # فارسی / English
│   ├── strings.py          # متن‌های رابط
│   └── labels.py           # نام فارسی ستون‌ها و مقادیر
└── ui/                     # رابط کاربری
    ├── theme.py            # رنگ‌ها و استایل
    ├── app.py              # پنجره‌ی اصلی (ترکیب mixinها)
    ├── patient_profile.py  # پرونده‌ی کامل بیمار
    └── mixins/
        ├── i18n.py         # ترجمه، قالب‌بندی، RTL/LTR
        ├── layout.py       # سایدبار، نوار بالا، وضعیت اتصال
        ├── auth.py         # ورود و خروج
        ├── dashboard.py    # داشبورد
        ├── tables.py       # نمایش جدول‌ها و CRUD
        └── dialogs.py      # دیالوگ اتصال و راهنما
```

**Architecture:** `ui → data / i18n / core` (dependencies flow one way only).
وابستگی‌ها یک‌طرفه است: رابط کاربری از لایه‌های دیتابیس، ترجمه و هسته استفاده می‌کند، نه برعکس.


