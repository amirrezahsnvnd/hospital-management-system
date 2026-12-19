-- =====================================================================
-- سامانه مدیریت بیمارستان  |  HOSPITAL MANAGEMENT SYSTEM  (SQL Server)
-- طراحی بر پایه‌ی مقاله‌ی Medium + فایل SQL درمان/صورتحساب، با داده‌ی نمونه‌ی فارسی
-- همه‌ی فایل را در SSMS اجرا کنید. (فایل با UTF-8 BOM ذخیره شده است.)
-- =====================================================================

IF DB_ID(N'HOSPITAL_DB') IS NULL
    CREATE DATABASE HOSPITAL_DB;
GO

USE HOSPITAL_DB;
GO

-- ---------------------------------------------------------------------
-- OPTIONAL RESET: برای جایگزینی جدول‌های قدیمی، علامت /* و */ را بردارید.
-- هشدار: همه‌ی داده‌های این جدول‌ها پاک می‌شود.
-- ---------------------------------------------------------------------
/*
DROP TABLE IF EXISTS dbo.Bills;
DROP TABLE IF EXISTS dbo.Treatments;
DROP TABLE IF EXISTS dbo.Surgeries;
DROP TABLE IF EXISTS dbo.DoctorOrders;
DROP TABLE IF EXISTS dbo.Admissions;
DROP TABLE IF EXISTS dbo.Prescriptions;
DROP TABLE IF EXISTS dbo.LabTests;
DROP TABLE IF EXISTS dbo.Appointments;
DROP TABLE IF EXISTS dbo.EmergencyContacts;
DROP TABLE IF EXISTS dbo.MedicalHistory;
DROP TABLE IF EXISTS dbo.Insurance;
DROP TABLE IF EXISTS dbo.Rooms;
DROP TABLE IF EXISTS dbo.Nurses;
DROP TABLE IF EXISTS dbo.Payroll;
DROP TABLE IF EXISTS dbo.Doctors;
DROP TABLE IF EXISTS dbo.Staff;
DROP TABLE IF EXISTS dbo.Patients;
DROP TABLE IF EXISTS dbo.Medications;
DROP TABLE IF EXISTS dbo.Departments;
DROP TABLE IF EXISTS dbo.Users;
DROP TABLE IF EXISTS dbo.Wards;
*/
GO

-- GUARD: اگر نسخه‌ی قدیمی جدول Patients وجود دارد، با پیام واضح متوقف شو
IF OBJECT_ID(N'dbo.Patients', N'U') IS NOT NULL
   AND COL_LENGTH('dbo.Patients', 'registration_date') IS NULL
BEGIN
    RAISERROR(N'Old Patients table detected. Uncomment the OPTIONAL RESET block above (it deletes old data) and run again.', 16, 1);
    SET NOEXEC ON;
END
GO

-- =====================================================================
-- 1. TABLES
-- =====================================================================

IF OBJECT_ID(N'dbo.Departments', N'U') IS NULL
CREATE TABLE dbo.Departments (
    id        INT IDENTITY(1,1) PRIMARY KEY,
    name      NVARCHAR(50) NOT NULL UNIQUE,
    head_name NVARCHAR(80) NULL,
    emp_count INT NOT NULL DEFAULT 0
);
GO

IF OBJECT_ID(N'dbo.Staff', N'U') IS NULL
CREATE TABLE dbo.Staff (
    id              INT IDENTITY(1,1) PRIMARY KEY,
    first_name      NVARCHAR(50) NOT NULL,
    last_name       NVARCHAR(50) NOT NULL,
    national_id     VARCHAR(10)  NOT NULL UNIQUE,
    emp_type        VARCHAR(20)  NOT NULL
        CHECK (emp_type IN ('Doctor','Nurse','Technician','Receptionist','Admin','Other')),
    email           VARCHAR(80)  NULL,
    address         NVARCHAR(150) NULL,
    dept_id         INT NOT NULL REFERENCES dbo.Departments(id),
    date_joining    DATE NULL,
    date_separation DATE NULL
);
GO

IF OBJECT_ID(N'dbo.Doctors', N'U') IS NULL
CREATE TABLE dbo.Doctors (
    id               INT IDENTITY(1,1) PRIMARY KEY,
    emp_id           INT NOT NULL UNIQUE REFERENCES dbo.Staff(id),
    specialty        NVARCHAR(60) NOT NULL,
    qualifications   NVARCHAR(60) NULL,
    dept_id          INT NOT NULL REFERENCES dbo.Departments(id),
    work_hours       NVARCHAR(60) NULL,
    years_experience INT NULL,
    hospital_branch  NVARCHAR(60) NULL,
    phone            VARCHAR(15) NULL
);
GO

IF OBJECT_ID(N'dbo.Patients', N'U') IS NULL
CREATE TABLE dbo.Patients (
    id                INT IDENTITY(1,1) PRIMARY KEY,
    national_id       VARCHAR(10)  NOT NULL UNIQUE,
    first_name        NVARCHAR(50) NOT NULL,
    last_name         NVARCHAR(50) NOT NULL,
    father_name       NVARCHAR(50) NULL,
    birth_date        DATE NULL,
    gender            VARCHAR(10) NULL CHECK (gender IN ('Male','Female')),
    blood_type        VARCHAR(5)  NULL,
    phone             VARCHAR(15) NULL,
    email             VARCHAR(80) NULL,
    address           NVARCHAR(150) NULL,
    registration_date DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE)
);
GO

IF OBJECT_ID(N'dbo.Nurses', N'U') IS NULL
CREATE TABLE dbo.Nurses (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    emp_id     INT NOT NULL UNIQUE REFERENCES dbo.Staff(id),
    dept_id    INT NOT NULL REFERENCES dbo.Departments(id),
    patient_id INT NULL REFERENCES dbo.Patients(id)
);
GO

IF OBJECT_ID(N'dbo.EmergencyContacts', N'U') IS NULL
CREATE TABLE dbo.EmergencyContacts (
    id           INT IDENTITY(1,1) PRIMARY KEY,
    patient_id   INT NOT NULL REFERENCES dbo.Patients(id),
    contact_name NVARCHAR(80) NOT NULL,
    phone        VARCHAR(15) NOT NULL,
    relation     NVARCHAR(30) NOT NULL
);
GO

IF OBJECT_ID(N'dbo.Payroll', N'U') IS NULL
CREATE TABLE dbo.Payroll (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    emp_id     INT NOT NULL UNIQUE REFERENCES dbo.Staff(id),
    account_no VARCHAR(25) NOT NULL UNIQUE,
    iban       VARCHAR(30) NULL,
    salary     DECIMAL(12,2) NOT NULL,
    bonus      DECIMAL(12,2) NULL
);
GO

IF OBJECT_ID(N'dbo.Medications', N'U') IS NULL
CREATE TABLE dbo.Medications (
    id        INT IDENTITY(1,1) PRIMARY KEY,
    name      NVARCHAR(80) NOT NULL,
    [usage]   NVARCHAR(MAX) NULL,
    quantity  INT NOT NULL DEFAULT 0,
    cost      DECIMAL(12,2) NULL,
    available BIT NOT NULL DEFAULT 1
);
GO

IF OBJECT_ID(N'dbo.MedicalHistory', N'U') IS NULL
CREATE TABLE dbo.MedicalHistory (
    id             INT IDENTITY(1,1) PRIMARY KEY,
    patient_id     INT NOT NULL UNIQUE REFERENCES dbo.Patients(id),
    allergies      NVARCHAR(200) NULL,
    pre_conditions NVARCHAR(200) NULL
);
GO

IF OBJECT_ID(N'dbo.Insurance', N'U') IS NULL
CREATE TABLE dbo.Insurance (
    id               INT IDENTITY(1,1) PRIMARY KEY,
    patient_id       INT NOT NULL REFERENCES dbo.Patients(id),
    policy_number    VARCHAR(20) NOT NULL UNIQUE,
    ins_code         VARCHAR(20) NULL,
    company          NVARCHAR(80) NULL,
    plan_name        NVARCHAR(40) NULL,
    coverage_percent INT NULL CHECK (coverage_percent BETWEEN 0 AND 100),
    co_pay           DECIMAL(12,2) NULL,
    end_date         DATE NULL,
    maternity        BIT NOT NULL DEFAULT 0,
    dental           BIT NOT NULL DEFAULT 0,
    optical          BIT NOT NULL DEFAULT 0,
    fraud_flag       BIT NOT NULL DEFAULT 0
);
GO

IF OBJECT_ID(N'dbo.Rooms', N'U') IS NULL
CREATE TABLE dbo.Rooms (
    id          INT IDENTITY(1,1) PRIMARY KEY,
    room_number VARCHAR(10) NOT NULL UNIQUE,
    room_type   NVARCHAR(50) NOT NULL,
    dept_id     INT NOT NULL REFERENCES dbo.Departments(id),
    patient_id  INT NULL REFERENCES dbo.Patients(id),
    cost        DECIMAL(12,2) NULL
);
GO

IF OBJECT_ID(N'dbo.Admissions', N'U') IS NULL
CREATE TABLE dbo.Admissions (
    id             INT IDENTITY(1,1) PRIMARY KEY,
    patient_id     INT NOT NULL REFERENCES dbo.Patients(id),
    dept_id        INT NOT NULL REFERENCES dbo.Departments(id),
    room_id        INT NULL REFERENCES dbo.Rooms(id),
    doctor_id      INT NULL REFERENCES dbo.Doctors(id),
    admission_date DATETIME NOT NULL DEFAULT GETDATE(),
    discharge_date DATETIME NULL,
    symptoms       NVARCHAR(MAX) NULL,
    diagnosis      NVARCHAR(MAX) NULL,
    status         VARCHAR(20) NOT NULL DEFAULT 'Admitted'
        CHECK (status IN ('Admitted','Discharged','Transferred'))
);
GO

IF OBJECT_ID(N'dbo.DoctorOrders', N'U') IS NULL
CREATE TABLE dbo.DoctorOrders (
    id           INT IDENTITY(1,1) PRIMARY KEY,
    admission_id INT NOT NULL REFERENCES dbo.Admissions(id),
    doctor_id    INT NULL REFERENCES dbo.Doctors(id),
    order_date   DATETIME NOT NULL DEFAULT GETDATE(),
    order_text   NVARCHAR(MAX) NOT NULL,
    status       VARCHAR(20) NOT NULL DEFAULT 'Active'
        CHECK (status IN ('Active','Done','Cancelled'))
);
GO

IF OBJECT_ID(N'dbo.Surgeries', N'U') IS NULL
CREATE TABLE dbo.Surgeries (
    id           INT IDENTITY(1,1) PRIMARY KEY,
    admission_id INT NOT NULL REFERENCES dbo.Admissions(id),
    surgeon_id   INT NULL REFERENCES dbo.Doctors(id),
    surgery_name NVARCHAR(150) NOT NULL,
    surgery_date DATETIME NULL,
    notes        NVARCHAR(MAX) NULL,
    status       VARCHAR(20) NOT NULL DEFAULT 'Planned'
        CHECK (status IN ('Planned','Done','Cancelled'))
);
GO

IF OBJECT_ID(N'dbo.LabTests', N'U') IS NULL
CREATE TABLE dbo.LabTests (
    id            INT IDENTITY(1,1) PRIMARY KEY,
    patient_id    INT NOT NULL REFERENCES dbo.Patients(id),
    doctor_id     INT NOT NULL REFERENCES dbo.Doctors(id),
    technician_id INT NULL REFERENCES dbo.Staff(id),
    test_name     NVARCHAR(100) NOT NULL,
    test_date     DATE NOT NULL,
    result        NVARCHAR(MAX) NULL,
    cost          DECIMAL(12,2) NULL
);
GO

IF OBJECT_ID(N'dbo.Prescriptions', N'U') IS NULL
CREATE TABLE dbo.Prescriptions (
    id                INT IDENTITY(1,1) PRIMARY KEY,
    patient_id        INT NOT NULL REFERENCES dbo.Patients(id),
    doctor_id         INT NOT NULL REFERENCES dbo.Doctors(id),
    medication_id     INT NOT NULL REFERENCES dbo.Medications(id),
    prescription_date DATE NULL,
    dosage            INT NULL,
    instructions      NVARCHAR(200) NULL
);
GO

IF OBJECT_ID(N'dbo.Appointments', N'U') IS NULL
CREATE TABLE dbo.Appointments (
    id               INT IDENTITY(1,1) PRIMARY KEY,
    patient_id       INT NOT NULL REFERENCES dbo.Patients(id),
    doctor_id        INT NOT NULL REFERENCES dbo.Doctors(id),
    scheduled_on     DATETIME NOT NULL DEFAULT GETDATE(),
    appointment_date DATE NULL,
    appointment_time TIME NULL,
    reason_for_visit NVARCHAR(200) NULL,
    status           VARCHAR(20) NOT NULL DEFAULT 'Scheduled'
        CHECK (status IN ('Scheduled','Completed','Cancelled'))
);
GO

-- درمان‌ها (از فایل SQL دوم): هر درمان به یک نوبت یا یک بستری وصل است
IF OBJECT_ID(N'dbo.Treatments', N'U') IS NULL
CREATE TABLE dbo.Treatments (
    id             INT IDENTITY(1,1) PRIMARY KEY,
    appointment_id INT NULL REFERENCES dbo.Appointments(id),
    admission_id   INT NULL REFERENCES dbo.Admissions(id),
    treatment_type NVARCHAR(60) NOT NULL,
    description    NVARCHAR(300) NULL,
    cost           DECIMAL(12,2) NOT NULL DEFAULT 0,
    treatment_date DATE NULL
);
GO

IF OBJECT_ID(N'dbo.Bills', N'U') IS NULL
CREATE TABLE dbo.Bills (
    id                INT IDENTITY(1,1) PRIMARY KEY,
    patient_id        INT NOT NULL REFERENCES dbo.Patients(id),
    insurance_id      INT NULL REFERENCES dbo.Insurance(id),
    treatment_id      INT NULL REFERENCES dbo.Treatments(id),
    bill_date         DATE NOT NULL,
    room_cost         DECIMAL(12,2) NOT NULL DEFAULT 0,
    test_cost         DECIMAL(12,2) NOT NULL DEFAULT 0,
    med_cost          DECIMAL(12,2) NOT NULL DEFAULT 0,
    other_charges     DECIMAL(12,2) NOT NULL DEFAULT 0,
    total             DECIMAL(12,2) NOT NULL DEFAULT 0,
    remaining_balance DECIMAL(12,2) NOT NULL DEFAULT 0,
    payment_method    VARCHAR(20) NOT NULL DEFAULT 'Cash'
        CHECK (payment_method IN ('Cash','Card','Insurance','Online')),
    payment_status    VARCHAR(20) NOT NULL DEFAULT 'Pending'
        CHECK (payment_status IN ('Paid','Pending','Failed'))
);
GO

IF OBJECT_ID(N'dbo.Users', N'U') IS NULL
CREATE TABLE dbo.Users (
    id         INT IDENTITY(1,1) PRIMARY KEY,
    username   VARCHAR(50)  NOT NULL UNIQUE,
    [password] VARCHAR(255) NOT NULL,
    role       VARCHAR(20)  NOT NULL
        CHECK (role IN ('Admin','Doctor','Nurse','Receptionist'))
);
GO

-- =====================================================================
-- 2. داده‌ی نمونه‌ی فارسی (هر بلوک فقط وقتی جدولش خالی است اجرا می‌شود)
--    مقدارهای ثابت (Male/Female، Scheduled، Paid ...) انگلیسی می‌مانند و
--    برنامه آن‌ها را فارسی نمایش می‌دهد.
-- =====================================================================

IF NOT EXISTS (SELECT 1 FROM dbo.Departments)
INSERT INTO dbo.Departments (name, head_name) VALUES
    (N'اورژانس',            N'دکتر نظری'),
    (N'قلب و عروق',         N'دکتر امینی'),
    (N'داخلی',              N'دکتر جعفری'),
    (N'جراحی',              N'دکتر نظری'),
    (N'مراقبت‌های ویژه',    N'دکتر امینی'),
    (N'مغز و اعصاب',        N'دکتر هاشمی');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Staff)
INSERT INTO dbo.Staff (first_name, last_name, national_id, emp_type, email, address, dept_id, date_joining) VALUES
    (N'کامران', N'امینی',  '1100000001', 'Doctor',       'amini@hospital.local',   N'تهران، خیابان ولیعصر', 2, '2015-03-01'),
    (N'نیما',   N'جعفری', '1100000002', 'Doctor',       'jafari@hospital.local',  N'تهران، خیابان شریعتی', 3, '2016-05-10'),
    (N'امید',   N'هاشمی', '1100000003', 'Doctor',       'hashemi@hospital.local', N'تهران، سعادت‌آباد',    6, '2017-09-01'),
    (N'فرهاد',  N'نظری',  '1100000004', 'Doctor',       'nazari@hospital.local',  N'تهران، پاسداران',      4, '2014-01-15'),
    (N'لیلا',   N'ملکی',  '1100000005', 'Doctor',       'maleki@hospital.local',  N'تهران، میرداماد',      3, '2019-11-20'),
    (N'سارا',   N'احمدی', '1100000006', 'Nurse',        'sara@hospital.local',    N'تهران، ونک',           3, '2020-02-01'),
    (N'مریم',   N'کریمی', '1100000007', 'Nurse',        'maryam@hospital.local',  N'تهران، تجریش',         2, '2021-06-15'),
    (N'رضا',    N'تهرانی','1100000008', 'Technician',   'reza@hospital.local',    N'تهران، شهرک غرب',      3, '2018-04-01'),
    (N'ندا',    N'رحیمی', '1100000009', 'Receptionist', 'neda@hospital.local',    N'تهران، کریم‌خان',      1, '2022-01-10');
GO

UPDATE d SET emp_count = (SELECT COUNT(*) FROM dbo.Staff s WHERE s.dept_id = d.id)
FROM dbo.Departments d;
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Doctors)
INSERT INTO dbo.Doctors (emp_id, specialty, qualifications, dept_id, work_hours, years_experience, hospital_branch, phone) VALUES
    (1, N'متخصص قلب و عروق',    N'دکترای تخصصی', 2, N'۸ صبح تا ۲ بعدازظهر',  15, N'شعبه مرکزی', '09121110001'),
    (2, N'متخصص غدد',           N'دکترای تخصصی', 3, N'۹ صبح تا ۱ بعدازظهر',  12, N'شعبه مرکزی', '09121110002'),
    (3, N'متخصص مغز و اعصاب',   N'فوق تخصص',     6, N'۱۰ صبح تا ۴ بعدازظهر', 10, N'شعبه شمال',  '09121110003'),
    (4, N'جراح عمومی',          N'دکترای تخصصی', 4, N'۸ صبح تا ۳ بعدازظهر',  17, N'شعبه مرکزی', '09121110004'),
    (5, N'متخصص پوست',          N'دکترای تخصصی', 3, N'۱ تا ۵ بعدازظهر',       6, N'شعبه شمال',  '09121110005');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Patients)
INSERT INTO dbo.Patients (national_id, first_name, last_name, father_name, birth_date, gender, blood_type, phone, email, address, registration_date) VALUES
    ('0012345678', N'علی',   N'رضایی',   N'حسن',    '1990-05-01', 'Male',   'A+',  '09120000001', 'ali@mail.local',  N'تهران، تهرانپارس', '2025-05-01'),
    ('0023456789', N'سارا',  N'محمدی',   N'مهدی',   '1985-12-12', 'Female', 'O+',  '09120000002', 'sara@mail.local', N'تهران، نارمک',     '2025-05-03'),
    ('0034567890', N'مینا',  N'احمدی',   N'کریم',   '2000-03-22', 'Female', 'B+',  '09120000003', NULL,              N'کرج، گوهردشت',     '2025-05-05'),
    ('0045678901', N'حسین',  N'کیانی',   N'عباس',   '1975-09-15', 'Male',   'AB-', '09120000004', NULL,              N'تهران، پیروزی',    '2025-05-08'),
    ('0056789012', N'رضا',   N'کریمی',   N'ابراهیم','1995-11-05', 'Male',   'O+',  '09120000005', 'reza@mail.local', N'تهران، جنت‌آباد',  '2025-05-10');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Nurses)
INSERT INTO dbo.Nurses (emp_id, dept_id, patient_id) VALUES (6, 3, 1), (7, 2, 4);
GO

IF NOT EXISTS (SELECT 1 FROM dbo.EmergencyContacts)
INSERT INTO dbo.EmergencyContacts (patient_id, contact_name, phone, relation) VALUES
    (1, N'حسن رضایی',     '09130000001', N'پدر'),
    (2, N'احمد محمدی',    '09130000002', N'همسر'),
    (3, N'زهرا احمدی',    '09130000003', N'مادر'),
    (4, N'مجتبی کیانی',   '09130000004', N'پسر'),
    (5, N'فاطمه کریمی',   '09130000005', N'خواهر');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Payroll)
INSERT INTO dbo.Payroll (emp_id, account_no, iban, salary, bonus) VALUES
    (1, 'ACC-0001', 'IR000000000000000000000001', 90000000, 5000000),
    (2, 'ACC-0002', 'IR000000000000000000000002', 85000000, 4000000),
    (3, 'ACC-0003', 'IR000000000000000000000003', 87000000, 3000000),
    (4, 'ACC-0004', 'IR000000000000000000000004', 95000000, 6000000),
    (5, 'ACC-0005', 'IR000000000000000000000005', 78000000, 2000000),
    (6, 'ACC-0006', 'IR000000000000000000000006', 35000000, 1000000),
    (7, 'ACC-0007', 'IR000000000000000000000007', 35000000, 1000000),
    (8, 'ACC-0008', 'IR000000000000000000000008', 30000000, 800000),
    (9, 'ACC-0009', 'IR000000000000000000000009', 26000000, 500000);
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Medications)
INSERT INTO dbo.Medications (name, [usage], quantity, cost, available) VALUES
    (N'متفورمین',      N'برای کنترل دیابت',      500, 45000,  1),
    (N'آتورواستاتین',  N'کنترل کلسترول خون',     300, 82000,  1),
    (N'ونتولین',       N'اسپری تنفسی برای آسم',  120, 120000, 1),
    (N'لوزارتان',      N'کنترل فشار خون',        0,   67500,  0),
    (N'امپرازول',      N'مشکلات و ترشح معده',    400, 39000,  1);
GO

IF NOT EXISTS (SELECT 1 FROM dbo.MedicalHistory)
INSERT INTO dbo.MedicalHistory (patient_id, allergies, pre_conditions) VALUES
    (1, N'ندارد',       N'دیابت'),
    (2, N'پنی‌سیلین',   N'فشار خون بالا'),
    (3, N'گرده گل',     N'آسم'),
    (4, N'ندارد',       N'بیماری قلبی'),
    (5, N'ندارد',       N'سالم');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Insurance)
INSERT INTO dbo.Insurance (patient_id, policy_number, ins_code, company, plan_name, coverage_percent, co_pay, end_date, maternity, dental, optical, fraud_flag) VALUES
    (1, 'POL-1001', 'INS-A', N'بیمه آسیا',  N'طلایی',     80,  100000, '2026-12-31', 0, 1, 0, 0),
    (2, 'POL-1002', 'INS-B', N'بیمه دانا',  N'نقره‌ای',   70,  150000, '2026-06-30', 1, 0, 0, 0),
    (3, 'POL-1003', 'INS-C', N'بیمه ملت',   N'طلایی',     90,  50000,  '2027-01-31', 0, 1, 1, 0),
    (4, 'POL-1004', 'INS-D', N'بیمه سینا',  N'پایه',      50,  200000, '2026-09-30', 0, 0, 0, 1),
    (5, 'POL-1005', 'INS-E', N'بیمه ایران', N'پلاتینیوم', 100, 0,      '2027-03-31', 1, 1, 1, 0);
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Rooms)
INSERT INTO dbo.Rooms (room_number, room_type, dept_id, patient_id, cost) VALUES
    ('301', N'عمومی', 3, 1,    800000),
    ('201', N'قلب',   2, 4,    1500000),
    ('401', N'جراحی', 4, NULL, 1200000),
    ('501', N'ویژه',  5, NULL, 3000000);
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Admissions)
INSERT INTO dbo.Admissions (patient_id, dept_id, room_id, doctor_id, admission_date, discharge_date, symptoms, diagnosis, status) VALUES
    (1, 3, 1, 2, '2025-06-01 09:30', NULL,               N'تشنگی زیاد، خستگی و تاری دید',     N'دیابت کنترل‌نشده',   'Admitted'),
    (4, 2, 2, 1, '2025-06-03 14:10', NULL,               N'درد قفسه سینه و تنگی نفس',         N'آنژین صدری مشکوک',  'Admitted'),
    (5, 4, 3, 4, '2025-06-04 08:00', '2025-06-07 12:00', N'درد شدید ناحیه شکم',               N'آپاندیسیت حاد',     'Discharged');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.DoctorOrders)
INSERT INTO dbo.DoctorOrders (admission_id, doctor_id, order_date, order_text, status) VALUES
    (1, 2, '2025-06-01 10:00', N'انسولین رگولار ۱۰ واحد زیرجلدی قبل از غذا؛ قند خون هر ۶ ساعت چک شود', 'Active'),
    (2, 1, '2025-06-03 15:00', N'نوار قلب فوری، آزمایش تروپونین، یک عدد آسپرین ۳۰۰ میلی‌گرم، استراحت مطلق', 'Done'),
    (3, 4, '2025-06-04 09:00', N'ناشتا، سرم وریدی، آماده‌سازی برای آپاندکتومی', 'Done');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Surgeries)
INSERT INTO dbo.Surgeries (admission_id, surgeon_id, surgery_name, surgery_date, notes, status) VALUES
    (3, 4, N'آپاندکتومی',            '2025-06-04 11:00', N'بدون عارضه',                          'Done'),
    (2, 1, N'آنژیوگرافی عروق کرونر', '2025-06-05 10:00', N'پس از مشخص شدن نتیجه نوار قلب انجام شود', 'Planned');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.LabTests)
INSERT INTO dbo.LabTests (patient_id, doctor_id, technician_id, test_name, test_date, result, cost) VALUES
    (1, 2, 8, N'قند خون',     '2025-05-10', N'بالا',         250000),
    (2, 4, 8, N'کلسترول',     '2025-05-12', N'طبیعی',        300000),
    (3, 3, 8, N'تست ریه',     '2025-05-13', N'ظرفیت پایین',  450000),
    (4, 1, 8, N'نوار قلب',    '2025-05-14', N'غیرطبیعی',     600000),
    (5, 5, 8, N'اسید معده',   '2025-05-15', N'خفیف',         200000);
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Prescriptions)
INSERT INTO dbo.Prescriptions (patient_id, doctor_id, medication_id, prescription_date, dosage, instructions) VALUES
    (1, 2, 1, '2025-06-01', 60, N'روزی دو بار، بعد از غذا'),
    (2, 4, 4, '2025-06-01', 30, N'روزی یک عدد'),
    (3, 3, 3, '2025-06-02', 1,  N'۲ پاف در صورت نیاز'),
    (4, 1, 2, '2025-06-03', 30, N'یک عدد شب‌ها'),
    (5, 5, 5, '2025-06-04', 14, N'یک کپسول قبل از صبحانه');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Appointments)
INSERT INTO dbo.Appointments (patient_id, doctor_id, appointment_date, appointment_time, reason_for_visit, status) VALUES
    (1, 2, '2025-06-10', '09:30', N'کنترل قند خون',      'Scheduled'),
    (2, 1, '2025-06-11', '10:00', N'کنترل فشار خون',     'Completed'),
    (3, 3, '2025-06-12', '11:15', N'سردرد مکرر',         'Scheduled'),
    (4, 4, '2025-06-13', '08:45', N'مشاوره پیش از عمل',  'Cancelled'),
    (5, 5, '2025-06-14', '13:30', N'حساسیت پوستی',       'Scheduled');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Treatments)
INSERT INTO dbo.Treatments (appointment_id, admission_id, treatment_type, description, cost, treatment_date) VALUES
    (1,    NULL, N'ویزیت', N'ویزیت تخصصی و تنظیم دوز انسولین', 400000,  '2025-06-10'),
    (2,    NULL, N'ویزیت', N'کنترل فشار خون و نوار قلب',        550000,  '2025-06-11'),
    (3,    NULL, N'آزمایش',N'ارزیابی عملکرد ریه',               450000,  '2025-06-12'),
    (NULL, 3,    N'جراحی', N'آپاندکتومی',                       3500000, '2025-06-04'),
    (5,    NULL, N'ویزیت', N'ویزیت پوست',                       350000,  '2025-06-14');
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Bills)
INSERT INTO dbo.Bills (patient_id, insurance_id, treatment_id, bill_date, room_cost, test_cost, med_cost, other_charges, total, remaining_balance, payment_method, payment_status) VALUES
    (1, 1, 1,    '2025-06-02', 1600000, 250000, 180000, 400000,  2430000, 486000,  'Card',      'Paid'),
    (4, 4, NULL, '2025-06-05', 3000000, 600000, 450000, 1200000, 5250000, 5250000, 'Cash',      'Pending'),
    (5, 5, 4,    '2025-06-07', 3600000, 200000, 120000, 2000000, 5920000, 0,       'Insurance', 'Paid');
GO

-- کاربران نمونه (رمزها با PBKDF2 هش شده‌اند):
--   admin1 / admin123   dr_amini / doctor123   nurse1 / nurse123   reception1 / reception123
-- پیش از استفاده‌ی واقعی حتماً رمزها را عوض کنید.
IF NOT EXISTS (SELECT 1 FROM dbo.Users)
INSERT INTO dbo.Users (username, [password], role) VALUES
    ('admin1',     'pbkdf2_sha256$310000$bad11cb37ff4aab3401a8ae94677d785$1635d6801fe3924bdf5d07ec9d2603ff99752e1e454fd8e522f19eb9ce6612bf', 'Admin'),
    ('dr_amini',   'pbkdf2_sha256$310000$648960cb3f7aa6b0ff54929b5c94bce8$8f24bc17eaf1050613051c69c3f1847dba325262936a256c1edd31e50c70ffb4', 'Doctor'),
    ('nurse1',     'pbkdf2_sha256$310000$dea89afd022c0e5a6090e081ca6d6745$77c8ae7a82d52b1e7d0ff8c73bb00bbf48fb06ff70139a8b9475e2b55949b58d', 'Nurse'),
    ('reception1', 'pbkdf2_sha256$310000$8170570eaa866a467701d1c1444f6c91$37a7ae8d8cb1e69e127a5cfff7974cd899d653422a1bc89ca93ad5a76f55c3c2', 'Receptionist');
GO

-- =====================================================================
-- 3. VIEW: پرونده‌ی کامل بیمار در یک ردیف
-- =====================================================================
IF OBJECT_ID(N'dbo.vw_PatientFile', N'V') IS NOT NULL DROP VIEW dbo.vw_PatientFile;
GO
CREATE VIEW dbo.vw_PatientFile AS
SELECT
    p.id AS patient_id, p.national_id, p.first_name, p.last_name,
    p.first_name + N' ' + p.last_name AS full_name,
    p.father_name, p.gender, p.birth_date,
    DATEDIFF(YEAR, p.birth_date, GETDATE()) AS age,
    p.blood_type, p.phone,
    a.admission_date, a.discharge_date,
    dep.name AS ward, rm.room_number,
    a.symptoms, a.diagnosis, a.status AS admission_status,
    ds.first_name + N' ' + ds.last_name AS attending_doctor,
    lo.order_text AS latest_doctor_order,
    sg.surgery_name, sg.surgery_date, sg.status AS surgery_status
FROM dbo.Patients p
OUTER APPLY (SELECT TOP 1 x.* FROM dbo.Admissions x
             WHERE x.patient_id = p.id ORDER BY x.admission_date DESC) a
LEFT JOIN dbo.Departments dep ON dep.id = a.dept_id
LEFT JOIN dbo.Rooms       rm  ON rm.id  = a.room_id
LEFT JOIN dbo.Doctors     dd  ON dd.id  = a.doctor_id
LEFT JOIN dbo.Staff       ds  ON ds.id  = dd.emp_id
OUTER APPLY (SELECT TOP 1 o.order_text FROM dbo.DoctorOrders o
             WHERE o.admission_id = a.id ORDER BY o.order_date DESC) lo
OUTER APPLY (SELECT TOP 1 s.surgery_name, s.surgery_date, s.status FROM dbo.Surgeries s
             WHERE s.admission_id = a.id ORDER BY s.surgery_date DESC) sg;
GO

-- =====================================================================
-- 4. گزارش‌ها (کوئری‌های مقاله + فایل SQL دوم، به T-SQL تبدیل شده)
--    توجه: در SQL Server نمی‌توان GROUP BY 1,2,3 نوشت و LIMIT وجود ندارد (TOP).
-- =====================================================================

-- Q0. پرونده کامل بیماران
SELECT * FROM dbo.vw_PatientFile ORDER BY patient_id;
GO

-- Q1. تعداد نوبت‌های هر پزشک
SELECT d.id AS doctor_id, s.first_name, s.last_name, COUNT(a.id) AS total_appointments
FROM dbo.Doctors d
JOIN dbo.Staff s ON s.id = d.emp_id
LEFT JOIN dbo.Appointments a ON a.doctor_id = d.id
GROUP BY d.id, s.first_name, s.last_name;
GO

-- Q2. لیست درمان‌ها با نام بیمار و پزشک
SELECT t.id AS treatment_id, t.treatment_type, t.cost,
       p.first_name + N' ' + p.last_name AS patient,
       ds.first_name + N' ' + ds.last_name AS doctor
FROM dbo.Treatments t
LEFT JOIN dbo.Appointments a ON a.id = t.appointment_id
LEFT JOIN dbo.Doctors d      ON d.id = a.doctor_id
LEFT JOIN dbo.Staff ds       ON ds.id = d.emp_id
LEFT JOIN dbo.Patients p     ON p.id = a.patient_id;
GO

-- Q3. جمع هزینه‌ی درمان برای هر بیمار
SELECT p.id, p.first_name, p.last_name, SUM(t.cost) AS total_cost
FROM dbo.Appointments a
JOIN dbo.Treatments t ON t.appointment_id = a.id
JOIN dbo.Patients p   ON p.id = a.patient_id
GROUP BY p.id, p.first_name, p.last_name;
GO

-- Q4. میانگین و جمع هزینه به تفکیک نوع درمان
SELECT treatment_type, AVG(cost) AS avg_cost, SUM(cost) AS sum_cost
FROM dbo.Treatments
GROUP BY treatment_type;
GO

-- Q5. تعداد نوبت‌ها در هر شعبه
SELECT d.hospital_branch, COUNT(a.id) AS total_appointments
FROM dbo.Doctors d
LEFT JOIN dbo.Appointments a ON a.doctor_id = d.id
GROUP BY d.hospital_branch;
GO

-- Q6. پزشکانی که بیش از N نوبت دارند (با داده‌ی نمونه N=0؛ برای واقعی ۱۰ بگذارید)
SELECT d.id, s.first_name, s.last_name, COUNT(a.id) AS total_appointments
FROM dbo.Doctors d
JOIN dbo.Staff s ON s.id = d.emp_id
LEFT JOIN dbo.Appointments a ON a.doctor_id = d.id
GROUP BY d.id, s.first_name, s.last_name
HAVING COUNT(a.id) > 0;
GO

-- Q7. گران‌ترین نوع درمان
SELECT TOP 1 treatment_type, SUM(cost) AS treatment_cost
FROM dbo.Treatments
GROUP BY treatment_type
ORDER BY SUM(cost) DESC;
GO

-- Q8. رتبه‌بندی پزشکان بر اساس تعداد نوبت
SELECT d.id, s.first_name, s.last_name, COUNT(a.id) AS total_appointments,
       RANK() OVER (ORDER BY COUNT(a.id) DESC) AS rnk
FROM dbo.Doctors d
JOIN dbo.Staff s ON s.id = d.emp_id
LEFT JOIN dbo.Appointments a ON a.doctor_id = d.id
GROUP BY d.id, s.first_name, s.last_name;
GO

-- Q9. بیمارانی که جمع صورتحسابشان از حد مشخص بیشتر است
SELECT p.id, p.first_name, p.last_name, SUM(b.total) AS total_billing_amount
FROM dbo.Bills b
JOIN dbo.Patients p ON p.id = b.patient_id
GROUP BY p.id, p.first_name, p.last_name
HAVING SUM(b.total) > 1000000
ORDER BY total_billing_amount DESC;
GO

-- Q10. سه بیمار با بیشترین مبلغ صورتحساب
SELECT TOP 3 p.id, p.first_name, p.last_name, SUM(b.total) AS total_billing_amount
FROM dbo.Bills b
JOIN dbo.Patients p ON p.id = b.patient_id
GROUP BY p.id, p.first_name, p.last_name
ORDER BY total_billing_amount DESC;
GO

-- Q11. بیماران دارای صورتحساب پرداخت‌نشده (در انتظار / ناموفق)
SELECT p.id, p.first_name, p.last_name, p.phone, b.total, b.remaining_balance, b.payment_status
FROM dbo.Patients p
JOIN dbo.Bills b ON b.patient_id = p.id
WHERE b.payment_status IN ('Pending', 'Failed');
GO

-- Q12. بیماران بستری در حال حاضر به تفکیک بخش
SELECT dep.name AS ward, p.national_id, p.first_name, p.last_name, a.admission_date, a.symptoms
FROM dbo.Admissions a
JOIN dbo.Patients p      ON p.id = a.patient_id
JOIN dbo.Departments dep ON dep.id = a.dept_id
WHERE a.status = 'Admitted'
ORDER BY dep.name, a.admission_date;
GO

SET NOEXEC OFF;
GO
