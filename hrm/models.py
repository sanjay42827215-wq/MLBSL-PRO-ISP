"""
HRMS Models - Human Resource Management System schema.

Tables:
    - Role / Permission / RolePermission  (RBAC)
    - User                                (Admin / HR accounts, linked to Django auth)
    - Department / Position               (org structure)
    - Employee                            (core HR record)
    - Attendance                          (daily check-in/out)
    - LeaveType / Leave                   (leave management)
    - Payroll / Payslip                   (payroll)
    - Notification / ActivityLog          (system)
"""
from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base model providing created_at / updated_at columns."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# ---------------------------------------------------------------------------
# 1. Roles & Permissions (RBAC)
# ---------------------------------------------------------------------------
class Role(TimeStampedModel):
    """User roles e.g. Admin, HR Manager."""

    name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "roles"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Permission(TimeStampedModel):
    """Granular permissions e.g. 'can_manage_payroll'."""

    name = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = "permissions"
        ordering = ["name"]

    def __str__(self):
        return self.name


class RolePermission(TimeStampedModel):
    """Many-to-Many: roles <-> permissions."""

    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(
        Permission, on_delete=models.CASCADE, related_name="role_permissions"
    )

    class Meta:
        db_table = "role_permissions"
        verbose_name = "Role permission"
        constraints = [
            models.UniqueConstraint(
                fields=["role", "permission"], name="unique_role_permission"
            )
        ]

    def __str__(self):
        return f"{self.role} -> {self.permission}"


class User(models.Model):
    """
    HRMS user accounts (Admins / HR staff).
    Extends Django's built-in auth user via OneToOne; role_id maps to roles.id.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="hrm_profile",
    )
    role = models.ForeignKey(
        Role, on_delete=models.PROTECT, related_name="users", null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]

    def __str__(self):
        return self.user.get_username()


# ---------------------------------------------------------------------------
# 2. Organization structure
# ---------------------------------------------------------------------------
class Department(TimeStampedModel):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "departments"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Position(TimeStampedModel):
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="positions"
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "positions"
        ordering = ["title"]
        constraints = [
            models.UniqueConstraint(
                fields=["department", "title"], name="unique_position_per_department"
            )
        ]

    def __str__(self):
        return f"{self.title} ({self.department})"


# ---------------------------------------------------------------------------
# 3. Employees
# ---------------------------------------------------------------------------
class Employee(TimeStampedModel):
    class Gender(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        TERMINATED = "terminated", "Terminated"

    employee_id = models.CharField(max_length=50, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    hire_date = models.DateField()
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="employees"
    )
    position = models.ForeignKey(
        Position, on_delete=models.PROTECT, related_name="employees"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )
    profile_photo = models.ImageField(upload_to="employees/photos/", blank=True, null=True)

    class Meta:
        db_table = "employees"
        ordering = ["employee_id"]

    def __str__(self):
        return f"{self.employee_id} - {self.get_full_name()}"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


# ---------------------------------------------------------------------------
# 4. Attendance
# ---------------------------------------------------------------------------
class Attendance(TimeStampedModel):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"
        LATE = "late", "Late"

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="attendances"
    )
    date = models.DateField()
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)

    class Meta:
        db_table = "attendances"
        ordering = ["-date"]
        verbose_name_plural = "attendances"
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "date"], name="unique_attendance_per_employee_day"
            )
        ]

    def __str__(self):
        return f"{self.employee} - {self.date} ({self.status})"


# ---------------------------------------------------------------------------
# 5. Leave Management
# ---------------------------------------------------------------------------
class LeaveType(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)  # e.g. Sick Leave, Vacation
    days_allowed = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "leave_types"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Leave(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="leaves"
    )
    leave_type = models.ForeignKey(
        LeaveType, on_delete=models.PROTECT, related_name="leaves"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_leaves",
    )

    class Meta:
        db_table = "leaves"
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.employee} - {self.leave_type} ({self.status})"


# ---------------------------------------------------------------------------
# 6. Payroll & Payslips
# ---------------------------------------------------------------------------
class Payroll(TimeStampedModel):
    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="payrolls"
    )
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2)
    bonus = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_salary = models.DecimalField(max_digits=12, decimal_places=2)
    pay_date = models.DateField()

    class Meta:
        db_table = "payrolls"
        ordering = ["-pay_date"]

    def __str__(self):
        return f"{self.employee} - {self.pay_date} ({self.net_salary})"


class Payslip(TimeStampedModel):
    payroll = models.ForeignKey(
        Payroll, on_delete=models.CASCADE, related_name="payslips"
    )
    generated_at = models.DateTimeField(auto_now_add=True)
    file_path = models.CharField(max_length=500, blank=True)

    class Meta:
        db_table = "payslips"
        ordering = ["-generated_at"]

    def __str__(self):
        return f"Payslip #{self.pk} (Payroll #{self.payroll_id})"


# ---------------------------------------------------------------------------
# 7. Notifications & Activity Logs
# ---------------------------------------------------------------------------
class Notification(TimeStampedModel):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="notifications"
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class ActivityLog(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="activity_logs"
    )
    action = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "activity_logs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} - {self.action}"
