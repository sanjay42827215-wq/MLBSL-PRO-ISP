# HRMS — Entity Relationship Diagram

## Mermaid ERD

```mermaid
erDiagram
    ROLES ||--o{ ROLE_PERMISSION : "has"
    PERMISSIONS ||--o{ ROLE_PERMISSION : "has"
    AUTH_USER ||--|| USERS : "1-to-1 profile"
    ROLES ||--o{ USERS : "assigned to"

    USERS ||--o{ LEAVES : "approves"
    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS ||--o{ ACTIVITY_LOGS : "generates"

    DEPARTMENTS ||--o{ POSITIONS : "contains"
    DEPARTMENTS ||--o{ EMPLOYEES : "has"
    POSITIONS ||--o{ EMPLOYEES : "held by"

    EMPLOYEES ||--o{ ATTENDANCES : "logs"
    EMPLOYEES ||--o{ LEAVES : "requests"
    EMPLOYEES ||--o{ PAYROLLS : "paid via"

    PAYROLLS ||--o{ PAYSLIPS : "generates"

    ROLES {
        bigint id PK
        string name UK "Admin, HR Manager"
        datetime created_at
        datetime updated_at
    }
    PERMISSIONS {
        bigint id PK
        string name UK
        datetime created_at
        datetime updated_at
    }
    ROLE_PERMISSIONS {
        bigint id PK
        bigint role_id FK
        bigint permission_id FK
        datetime created_at
        datetime updated_at
    }
    USERS {
        bigint id PK
        bigint user_id FK "auth_user 1-to-1"
        bigint role_id FK "nullable"
        datetime created_at
        datetime updated_at
    }
    DEPARTMENTS {
        bigint id PK
        string name UK
        text description
        datetime created_at
        datetime updated_at
    }
    POSITIONS {
        bigint id PK
        bigint department_id FK
        string title
        text description
        datetime created_at
        datetime updated_at
    }
    EMPLOYEES {
        bigint id PK
        string employee_id UK
        string first_name
        string last_name
        string email UK
        string phone
        string gender "male|female|other"
        date date_of_birth
        text address
        date hire_date
        bigint department_id FK
        bigint position_id FK
        string status "active|inactive|terminated"
        string profile_photo
        datetime created_at
        datetime updated_at
    }
    ATTENDANCES {
        bigint id PK
        bigint employee_id FK
        date date
        datetime check_in
        datetime check_out
        string status "present|absent|late"
        datetime created_at
        datetime updated_at
    }
    LEAVE_TYPES {
        bigint id PK
        string name UK "Sick Leave, Vacation..."
        int days_allowed
        datetime created_at
        datetime updated_at
    }
    LEAVES {
        bigint id PK
        bigint employee_id FK
        bigint leave_type_id FK
        date start_date
        date end_date
        text reason
        string status "pending|approved|rejected"
        bigint approved_by FK "users.id, nullable"
        datetime created_at
        datetime updated_at
    }
    PAYROLLS {
        bigint id PK
        bigint employee_id FK
        decimal basic_salary
        decimal bonus
        decimal deductions
        decimal net_salary
        date pay_date
        datetime created_at
        datetime updated_at
    }
    PAYSLIPS {
        bigint id PK
        bigint payroll_id FK
        datetime generated_at
        string file_path
        datetime created_at
        datetime updated_at
    }
    NOTIFICATIONS {
        bigint id PK
        bigint user_id FK
        string title
        text message
        bool is_read
        datetime created_at
        datetime updated_at
    }
    ACTIVITY_LOGS {
        bigint id PK
        bigint user_id FK
        string action
        text description
        string ip_address
        datetime created_at
    }
```

## Relationships Summary

| Relationship | Type | FK Column |
|---|---|---|
| users → roles | Many-to-One | `users.role_id` |
| roles ↔ permissions | Many-to-Many | via `role_permissions` |
| users ↔ auth_user | One-to-One | `users.user_id` |
| employees → departments | Many-to-One | `employees.department_id` |
| employees → positions | Many-to-One | `employees.position_id` |
| positions → departments | Many-to-One | `positions.department_id` |
| attendances → employees | Many-to-One | `attendances.employee_id` (unique per date) |
| leaves → employees | Many-to-One | `leaves.employee_id` |
| leaves → leave_types | Many-to-One | `leaves.leave_type_id` |
| leaves → users (approved_by) | Many-to-One | `leaves.approved_by_id` |
| payrolls → employees | Many-to-One | `payrolls.employee_id` |
| payslips → payrolls | One-to-Many | `payslips.payroll_id` |
| notifications → users | Many-to-One | `notifications.user_id` |
| activity_logs → users | Many-to-One | `activity_logs.user_id` |

## Design Notes

- **Timestamps**: `created_at` / `updated_at` come from the abstract `TimeStampedModel` (except `activity_logs`, which only records `created_at` as logs are immutable).
- **Users table**: `users` is an HRMS-specific profile table linked 1-to-1 with Django's `auth_user`; the login/auth layer stays with Django's built-in auth.
- **Money fields**: `DECIMAL(12,2)` — never floats for currency.
- **Referential integrity**: `PROTECT` on lookups that should never be deleted with orphaned records (departments, positions, leave types, roles); `CASCADE` for owned data (attendances, leaves, payrolls, notifications, logs); `SET_NULL` for `leaves.approved_by` so history survives user deletion.
- **Uniqueness**: one attendance record per employee per day; one position title per department; unique (role, permission) pairs.
