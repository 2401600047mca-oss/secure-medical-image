# 🧠 Business Rules & Logic Documentation

This document explicitly details the core **Business Rules**, control flows, and validation logic governing the Secure Medical Image Storage system.

## 1. Authentication & Business Rules
The system uses `Flask-Login` for session management, enforcing strict authentication rules.

*   **Login Flow**:
    1.  User submits credentials (Username/Password).
    2.  System retrieves the `User` record from SQLite.
    3.  **Validation**: A PBKDF2 (SHA-256) check compares the input password against the stored hash.
    4.  **Success**: An encrypted session cookie is issued.
    5.  **Failure**: Access is denied.

*   **Session Protection**:
    *   **Cookie Security**: `HttpOnly` and `Secure` flags prevents XSS hijacking.
    *   **User Loader**: A callback function validation user ID on every request to prevent accessing deleted accounts.

## 2. File Processing Logic (Upload Pipeline)
The core business value lies in the intelligent handling of different medical file formats.

```mermaid
graph TD
    A[User Uploads File] --> B{Check File Extension}
    B -- JPG/PNG --> C[Image Logic]
    B -- PDF --> D[PDF Logic]
    B -- DOCX --> E[Word Doc Logic]
    
    C --> C1[Add Visible Watermark]
    C1 --> C2[Embed Invisible LSB Data]
    C2 --> F[Encryption Stage]
    
    D --> D1[Creation Transparent Text Overlay]
    D1 --> D2[Merge Overlay with Pages]
    D2 --> F
    
    E --> E1[Access Document Header]
    E1 --> E2[Insert Watermark Text]
    E2 --> F
    
    F --> G[Generate SHA-256 Key from Secret]
    G --> H[AES-256 Encryption (CBC)]
    H --> I[Save .bin File to Disk]
```

## 3. Role-Based Access Control (RBAC) Logic
Strict rules govern who can perform what actions, enforced via middleware and route logic.

### **Administrator**
*   **Logic**: `if current_user.role == 'admin'`
*   **Permissions**:
    *   View System Dashboard.
    *   Register/Delete Doctor accounts.
*   **Restrictions**:
    *   **CANNOT** decrypt patient files (No access to private keys or patient context).
    *   **CANNOT** view patient medical history.

### **Doctor**
*   **Logic**: `if current_user.role == 'doctor'`
*   **Permissions**:
    *   Register Patients (creates a doctor-patient link).
    *   Upload/Encrypt files (updates `EncryptedFile` table).
    *   Decrypt files (logic checks `file.patient_id` in `doctor.assigned_patients`).

## 4. Encryption & Key Management Logic
The encryption logic strictly decouples the database from the file storage to ensure security integrity.

1.  **Key Isolation**:
    *   The "Secret Key" used for encryption is **NEVER** stored in the database.
    *   **Logic**: The doctor must manually provide the key during both Upload (Encryption) and Download (Decryption).
    *   **Impact**: Even if the database is compromised, the files remain unreadable without the offline keys known only to the doctors.

2.  **File Integrity Logic**:
    *   Upon Decryption, the system does not just dump the data; it attempts to reconstruct the original format using the metadata stored in `EncryptedFile.original_name`.

## 5. Security Validation Rules
*   **Input Sanitization**: `secure_filename()` is applied to all uploads to prevent directory traversal attacks.
*   **Extension Whitelisting**: Logic explicitly checks file extensions against a safe list (`ALLOWED_EXTENSIONS`) before processing starts.
*   **File Ownership Check**: The download route includes logic: `if file.patient.doctor_id != current_user.id: abort(403)`. This prevents Doctor A from downloading Doctor B's patient files.
