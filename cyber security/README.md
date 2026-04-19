# Secure Medical Image Storage and Transmission
## Encrypted with Chaos-Enhanced Algorithms & Watermarking

This project is a secure web-based application designed for the healthcare industry. It provides a robust solution for transmitting sensitive medical images (DICOM/PNG) while ensuring data integrity and confidentiality.

### 🌟 Key Features
1.  **Dual-Layer Security**:
    *   **LSB Watermarking**: Embeds Patient ID invisibly within the image pixels.
    *   **AES-256 Encryption**: Uses military-grade encryption with SHA-256 derived keys.
    *   **SQLAlchemy ORM**: Secure backend with SQLite database.
    *   **Authentication**: User registration and login system.

    *   **Verify**: Upload Decrypted Image -> Extract Hidden Patient ID.

### 🔑 User Authentication & Workflow

1.  **Secure Login System**:
    *   **Password Hashing**: Passwords are never stored in plain text. We use `Werkzeug`'s secure hashing (PBKDF2) to salt and hash passwords upon registration.
    *   **Session Management**: Flask-Login managers user sessions securely, handling logins, logouts, and access control checks for protected routes.
    *   **Role-Based Access Control (RBAC)**:
        *   **Admin**: Full access. Manage doctors, view all patients, view system stats.
        *   **Doctor**: Register patients, Upload & Watermark records, Encrypt/Decrypt files.
        *   **Patient**: (Future) View own medical history securely.

2.  **Registration Flow**:
    *   **Doctors**: Can only be registered by an Administrator to ensure system integrity.
    *   **Patients**: Are registered by their assigned Doctor.

### 🔐 Core Algorithms Implementation

### 🧠 Algorithm Implementation
**Applying Logic & Business Rules**

This project applies a combination of cryptographic algorithms, steganographic logic, and strict business rules to confirm data security.

#### **1. Digital Watermarking (Least Significant Bit - LSB)**
*   **Technique**: The Least Significant Bit (LSB) substitution method is used to embed hidden data.
*   **Process**:
    *   The patient ID secret message is converted into binary format.
    *   The binary bits are embedded into the least significant bit of the image's pixel values.
    *   **Chaos Enhancement**: A seeded random shuffle (using SHA-256 of the secret key) is used to distribute the bits randomly across the image, making it resistant to simple extraction without the key.
*   **Purpose**: Ensures authenticity and hidden attribution of the medical image to a specific patient.

#### **2. AES-256 Encryption (Advanced Encryption Standard)**
*   **Technique**: Symmetric-key algorithm using the AES cipher in CBC (Cipher Block Chaining) mode.
*   **Key Derivation**: The user-provided password is hashed using **SHA-256** to generate a cryptographically secure 256-bit key.
*   **Process**:
    *   **Padding**: Data is padded (PKCS7) to match the block size.
    *   **Encryption**: The file (Image/PDF/DOCX) is encrypted using the derived key and a random Initialization Vector (IV).
    *   **Output**: The IV is prepended to the encrypted data to allow for decryption.
*   **Purpose**: Guarantees confidentiality, ensuring that interceptors cannot view the medical records without the private key.

#### **3. Business Logic & Rules**
*   **Role-Based Constraints**:
    *   *Admins*: Manage system users but **cannot** decrypt or view sensitive patient files (Separation of Privilege).
    *   *Doctors*: Can only access and decrypt files for patients assigned to them (Data Ownership).
*   **Adaptive Processing Logic**:
    *   The system uses file-type detection logic to apply the correct watermarking algorithm (LSB for Images, Overlays for PDFs, Headers for DOCX) dynamically before encryption.

> **[View Detailed Business Logic & Workflow Diagrams](LOGIC_OVERVIEW.md)**

#### **4. Applying ML Models (Intelligent Security)**
While primarily algorithmic, the system architecture is designed to integrate Machine Learning models for enhanced security:
*   **Steganalysis (CNNs)**:
    *   Proposed use of Convolutional Neural Networks to scan uploaded images for pre-existing malicious steganography (malware hidden in pixels) before processing.
*   **Anomaly Detection (Isolation Forests)**:
    *   Analyzing user behavior logs (login times, decryption frequency) to detect outliers that may indicate a compromised doctor's account.

### 🗄️ Database Architecture

The application uses **SQLite** as its relational database management system, chosen for its portability and reliability. The database schema is managed using **SQLAlchemy ORM** (Object-Relational Mapping), which provides a secure and pythonic way to interact with the database.

> **[View Detailed Database Schema & SQL Queries](DATABASE_SCHEMA.md)**

#### **Key Models**:
1.  **User (`user` table)**:
    *   Stores authentication details (Username, Hashed Password).
    *   Manages Role-Based Access Control (Admin, Doctor, Patient).
    *   Contains Doctor profiles (Specialization, License ID, Contact Info).

2.  **Patient (`patient` table)**:
    *   Stores sensitive patient demographics (Name, DOB, Gender, Contact).
    *   Uses **Foreign Keys** to link patients to their assigned Doctor (`doctor_id`).
    *   Includes medical history and emergency contact details.

3.  **EncryptedFile (`encrypted_file` table)**:
    *   Tracks all uploaded medical records.
    *   Stores metadata: Original filename, File size, Upload timestamp.
    *   Links files to the specific Patient (`patient_id`) and the Doctor who uploaded it (`uploader_id`).
    *   **Security**: Does *not* store the actual file content or the encryption keys in the database. Only the path to the encrypted blob is stored.

### 🛠 Technology Stack

#### **Frontend (User Interface)**
-   **HTML5**: Structure and Semantic Markup
-   **CSS3**: Custom styling with Glassmorphism effects, Responsive Design
-   **JavaScript**: Dynamic interactions, validation

#### **Backend (Server & Logic)**
-   **Python 3.x**: Core programming language
-   **Flask**: Lightweight Web Framework (Routing, Templates, Request Handling)
-   **SQLite**: Lightweight Relational Database (SQLAlchemy ORM)
-   **Werkzeug**: Secure password hashing and utility functions
-   **Libraries**:
    -   `cryptography`: AES-256 Encryption
    -   `Pillow (PIL)`: Image Manipulations & Watermarking
    -   `OpenCV`: Advanced Image Processing (LSB Steganography)
    -   `PyPDF` & `ReportLab`: PDF Processing
    -   `python-docx`: Word Document Processing

### ⚠️ Challenges Faced

During the development of this secure medical transmission system, several key challenges were encountered and overcome:

1.  **Technical Issues**:
    *   **LSB Robustness**: Ensuring the invisible watermark survived simple file saving operations required careful handling of lossless formats (PNG) vs lossy ones (JPEG).
    *   **Format Compatibility**: Implementing watermarking across disparate file types (Images, PDFs, DOCX) required integrating three separate libraries (`OpenCV`, `PyPDF`, `python-docx`) with unified logic.
    *   **Cross-Platform Fonts**: ensuring the visible watermark looked consistent on both Windows and Linux required robust font fallback mechanisms.

2.  **Data Issues**:
    *   **Large File Handling**: Encrypting large high-resolution medical scans in memory posed potential performance bottlenecks, managed by optimized stream processing.
    *   **Data Integrity**: Ensuring that the decryption process perfectly restored the original file bit-for-bit, especially for strict binary formats like PDF.

3.  **Integration Problems**:
    *   **Library Conflicts**: Managing dependencies between `Pillow` and `OpenCV` for image processing.
    *   **Database Relationships**: designing a schema that securely links doctors, patients, and files without exposing sensitive data in the file system.

### 🔮 Future Enhancements

The following features are planned for future updates to make the project more powerful, scalable, and user-friendly:

1.  **Cloud Integration**:
    *   Migrate from local storage to secure cloud object storage (e.g., AWS S3 or Azure Blob Storage) for scalable handling of massive medical datasets.
    
2.  **Blockchain Auditing**:
    *   Implement an immutable blockchain ledger to log every access, encryption, and decryption event, providing tamper-proof audit trails for compliance (HIPAA/GDPR).

3.  **AI Diagnosis Assistance**:
    *   Integrate Machine Learning models to provide preliminary analysis or anomaly detection on the decrypted medical images to assist doctors.

4.  **Mobile Application**:
    *   Develop a dedicated mobile app (Flutter/React Native) for doctors to securely access records on-the-go.

5.  **Patient Portal**:
    *   Enable a restricted view for patients to securely access their own watermarked medical history.

### 🚀 Getting Started

1.  **Clone/Download** this repository.
2.  **Install Requirements**:
    ```bash
    pip install -r requirements.txt
    ```
3.  **Run the Application**:
    ```bash
    python app.py
    ```
4.  **Access**: Open `http://127.0.0.1:5000` in your browser.

### 🛡 Security Notice
-   The system relies on the strength of your password. Use a strong passphrase.
-   The `.bin` files are useless without the correct key.
-   Watermarking is fragile; do not compress images (e.g. via WhatsApp) or the watermark may be lost.

-   Watermarking is fragile; do not compress images (e.g. via WhatsApp) or the watermark may be lost.

### 🏁 Conclusion

This project successfully demonstrates a comprehensive approach to securing sensitive medical records. By combining military-grade **AES-256 encryption** with **LSB steganography** and visible watermarking, we have created a dual-layer defense system that ensures both confidentiality and authenticity.

**Key Achievements:**
*   **Unified Security Pipeline**: Seamlessly handles Images, PDFs, and Word Documents with format-specific watermarking logic.
*   **Robust Access Control**: Implemented a secure Role-Based Access Control (RBAC) system for Admins and Doctors.
*   **Scalable Architecture**: Built on a modular Flask backend with a reliable SQLite database, ready for future cloud migration.

The system addresses critical privacy concerns in healthcare data transmission, providing a reliable tool for medical practitioners to share records securely.

---
Developed by **2401600047mca-oss** for **MCA Final Year Project**
