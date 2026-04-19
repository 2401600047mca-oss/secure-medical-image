# Database Schema Documentation

This document provides a detailed overview of the database architecture, including the Entity-Relationship (ER) structure, table definitions, key relationships, and representative SQL creation scripts.

## 1. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USER ||--o{ PATIENT : manages
    USER ||--o{ ENCRYPTED_FILE : uploads
    PATIENT ||--o{ ENCRYPTED_FILE : owns
    USER {
        int id PK
        string username
        string role
        string full_name
        string license_id
    }
    PATIENT {
        int id PK
        int doctor_id FK
        int patient_user_id FK
        string name
        date dob
    }
    ENCRYPTED_FILE {
        int id PK
        int uploader_id FK
        int patient_id FK
        string filename
        string original_name
    }
```

## 2. Table Structure

### **User Table (`user`)**
Stores all system users including Administrators, Doctors, and potentially Patients (if they have login access).

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | Unique identifier for each user. |
| `username` | VARCHAR(150) | UNIQUE, NOT NULL | Login username. |
| `password` | VARCHAR(150) | NOT NULL | Hashed password string. |
| `role` | VARCHAR(20) | NOT NULL, DEFAULT 'doctor' | Access level: 'admin', 'doctor', 'patient'. |
| `full_name` | VARCHAR(150) | NULL | Full legal name. |
| `license_id` | VARCHAR(50) | NULL | For doctors: Medical license number. |
| `specialization` | VARCHAR(100) | NULL | For doctors: Medical specialty. |
| `contact_info` | VARCHAR(50) | NULL | Email or Phone. |

### **Patient Table (`patient`)**
Stores demographic and medical history data for patients.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | Unique identifier for each patient record. |
| `doctor_id` | INTEGER | FOREIGN KEY (Refs `user.id`), NOT NULL | The Doctor responsible for this patient. |
| `patient_user_id` | INTEGER | FOREIGN KEY (Refs `user.id`), NULL | Links to a User account if the patient registers. |
| `name` | VARCHAR(150) | NOT NULL | Full name of the patient. |
| `dob` | DATE | NOT NULL | Date of Birth. |
| `gender` | VARCHAR(10) | NOT NULL | Gender identity. |
| `medical_history` | TEXT | NULL | Brief medical notes or history. |
| `registration_date` | DATETIME | DEFAULT Current Time | When the record was created. |

### **Encrypted File Table (`encrypted_file`)**
Tracks metadata for all securely stored files. **Note:** The actual file content is stored on disk, not in the database.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | Unique file record ID. |
| `uploader_id` | INTEGER | FOREIGN KEY (Refs `user.id`), NOT NULL | User who uploaded the file. |
| `patient_id` | INTEGER | FOREIGN KEY (Refs `patient.id`), NULL | Patient whom the file belongs to. |
| `filename` | VARCHAR(255) | NOT NULL | Name of the encrypted binary file on disk. |
| `original_name` | VARCHAR(255) | NOT NULL | Original filename before encryption. |
| `file_size_bytes` | INTEGER | NULL | Size of the encrypted file. |
| `upload_date` | DATETIME | DEFAULT Current Time | Timestamp of upload. |

## 3. Primary & Foreign Keys

### **Primary Keys (PK)**
*   `user.id`: Unique ID for users.
*   `patient.id`: Unique ID for patient records.
*   `encrypted_file.id`: Unique ID for file records.

### **Foreign Keys (FK)**
*   `patient.doctor_id` -> `user.id`: Links a patient to their specific doctor.
*   `patient.patient_user_id` -> `user.id`: Optional link to a user login account.
*   `encrypted_file.uploader_id` -> `user.id`: Audits who performed the upload.
*   `encrypted_file.patient_id` -> `patient.id`: Associates a file with a specific medical record.

## 4. SQL Queries (Comparison for SQLite)

Below are the approximate SQL statements that would generate this schema (automatically handled by SQLAlchemy in the app).

```sql
-- Create User Table
CREATE TABLE user (
    id INTEGER NOT NULL, 
    username VARCHAR(150) NOT NULL, 
    password VARCHAR(150) NOT NULL, 
    role VARCHAR(20) NOT NULL, 
    full_name VARCHAR(150), 
    license_id VARCHAR(50), 
    specialization VARCHAR(100), 
    contact_info VARCHAR(50), 
    PRIMARY KEY (id), 
    UNIQUE (username)
);

-- Create Patient Table
CREATE TABLE patient (
    id INTEGER NOT NULL, 
    doctor_id INTEGER NOT NULL, 
    patient_user_id INTEGER, 
    name VARCHAR(150) NOT NULL, 
    dob DATE NOT NULL, 
    gender VARCHAR(10) NOT NULL, 
    medical_history TEXT, 
    registration_date DATETIME, 
    PRIMARY KEY (id), 
    FOREIGN KEY(doctor_id) REFERENCES user (id), 
    FOREIGN KEY(patient_user_id) REFERENCES user (id)
);

-- Create Encrypted File Table
CREATE TABLE encrypted_file (
    id INTEGER NOT NULL, 
    filename VARCHAR(255) NOT NULL, 
    original_name VARCHAR(255) NOT NULL, 
    upload_date DATETIME, 
    file_size_bytes INTEGER, 
    uploader_id INTEGER NOT NULL, 
    patient_id INTEGER, 
    PRIMARY KEY (id), 
    FOREIGN KEY(uploader_id) REFERENCES user (id), 
    FOREIGN KEY(patient_id) REFERENCES patient (id)
);
```
