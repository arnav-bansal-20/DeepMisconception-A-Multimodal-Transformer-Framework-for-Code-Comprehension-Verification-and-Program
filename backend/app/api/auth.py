"""JWT authentication routes: /api/auth/login, /api/auth/register, and /api/auth/me."""
from typing import Optional, Literal
from fastapi import APIRouter, Depends, HTTPException, Header, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database import get_db
from app.config import settings
from app.models.user import Student, Faculty
from app.models.classroom import Classroom
from app.services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class AuthLoginRequest(BaseModel):
    """Payload for signing in as a student or teacher."""
    role: Literal["student", "teacher"]
    user_id: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)
    classroom_id: Optional[str] = None
    classroom_name: Optional[str] = None


class AuthRegisterRequest(BaseModel):
    """Payload for registering a new student or teacher account."""
    role: Literal["student", "teacher"]
    user_id: str = Field(..., min_length=2, max_length=64)
    name: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=4, max_length=128)
    department: str = Field(default="Computer Science & Engineering", max_length=128)
    classroom_id: Optional[str] = None
    classroom_name: Optional[str] = None


class AuthUserPayload(BaseModel):
    """Authenticated user profile returned alongside the JWT."""
    role: Literal["student", "teacher"]
    id: str
    name: str
    department: Optional[str] = None
    classroomId: Optional[str] = None
    classroomName: Optional[str] = None
    classroomCode: Optional[str] = None
    teacherId: Optional[str] = None
    teacherName: Optional[str] = None


class AuthTokenResponse(BaseModel):
    """JWT login/register response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: AuthUserPayload


def _build_student_payload(student: Student, db: Session) -> AuthUserPayload:
    classroom = None
    if student.classroom_id:
        classroom = db.query(Classroom).filter(Classroom.id == student.classroom_id).first()
    return AuthUserPayload(
        role="student",
        id=student.student_id,
        name=student.name,
        classroomId=classroom.id if classroom else (student.classroom_id or ""),
        classroomName=classroom.name if classroom else (student.classroom_name or ""),
        classroomCode=classroom.code if classroom else "",
        teacherId=classroom.teacher_id if classroom else "",
        teacherName=classroom.teacher_name if classroom else "",
    )


def _build_faculty_payload(faculty: Faculty) -> AuthUserPayload:
    return AuthUserPayload(
        role="teacher",
        id=faculty.faculty_id,
        name=faculty.name,
        department=faculty.department,
    )


def _extract_bearer_token(authorization: Optional[str]) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return authorization.split(" ", 1)[1].strip()


def get_current_auth_claims(authorization: Optional[str] = Header(default=None)) -> dict:
    """FastAPI dependency to verify a Bearer JWT and return decoded claims."""
    token = _extract_bearer_token(authorization)
    claims = decode_access_token(token)
    if not claims:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return claims


@router.post("/login", response_model=AuthTokenResponse, summary="Authenticate and issue JWT")
def login(payload: AuthLoginRequest, db: Session = Depends(get_db)):
    """Verify student or faculty credentials and return a signed JWT access token."""
    clean_id = payload.user_id.strip()

    if payload.role == "student":
        student = db.query(Student).filter(Student.student_id == clean_id).first()
        if not student:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Student ID '{clean_id}' not found. Switch to Create Account to register.",
            )
        if student.password_hash:
            if not verify_password(payload.password, student.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Incorrect password for this Student ID.",
                )
        else:
            # First-time password binding for legacy seeded student accounts
            student.password_hash = hash_password(payload.password)

        if payload.classroom_id and payload.classroom_id != student.classroom_id:
            student.classroom_id = payload.classroom_id
            student.classroom_name = payload.classroom_name
        db.commit()
        db.refresh(student)

        user_payload = _build_student_payload(student, db)
        token = create_access_token(
            subject=student.student_id,
            role="student",
            extra_claims={"name": student.name},
        )
    else:
        faculty = db.query(Faculty).filter(Faculty.faculty_id == clean_id).first()
        if not faculty:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Faculty ID '{clean_id}' not found. Switch to Create Account to register.",
            )
        if faculty.password_hash:
            if not verify_password(payload.password, faculty.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Incorrect password for this Faculty ID.",
                )
        else:
            # First-time password binding for legacy seeded faculty accounts
            faculty.password_hash = hash_password(payload.password)
        db.commit()
        db.refresh(faculty)

        user_payload = _build_faculty_payload(faculty)
        token = create_access_token(
            subject=faculty.faculty_id,
            role="teacher",
            extra_claims={"name": faculty.name, "department": faculty.department},
        )

    return AuthTokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=user_payload,
    )


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student or faculty account and issue JWT",
)
def register(payload: AuthRegisterRequest, db: Session = Depends(get_db)):
    """Create a new student or faculty record with hashed password and return a JWT."""
    clean_id = payload.user_id.strip()
    clean_name = payload.name.strip()

    if payload.role == "student":
        existing = db.query(Student).filter(Student.student_id == clean_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Student ID '{clean_id}' is already registered. Please Sign In instead.",
            )
        student = Student(
            student_id=clean_id,
            name=clean_name,
            classroom_id=payload.classroom_id,
            classroom_name=payload.classroom_name,
            password_hash=hash_password(payload.password),
        )
        db.add(student)
        db.commit()
        db.refresh(student)

        user_payload = _build_student_payload(student, db)
        token = create_access_token(
            subject=student.student_id,
            role="student",
            extra_claims={"name": student.name},
        )
    else:
        existing = db.query(Faculty).filter(Faculty.faculty_id == clean_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Faculty ID '{clean_id}' is already registered. Please Sign In instead.",
            )
        clean_dept = payload.department.strip() or "Computer Science & Engineering"
        faculty = Faculty(
            faculty_id=clean_id,
            name=clean_name,
            department=clean_dept,
            password_hash=hash_password(payload.password),
        )
        db.add(faculty)
        db.commit()
        db.refresh(faculty)

        user_payload = _build_faculty_payload(faculty)
        token = create_access_token(
            subject=faculty.faculty_id,
            role="teacher",
            extra_claims={"name": faculty.name, "department": faculty.department},
        )

    return AuthTokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=user_payload,
    )


@router.get("/me", response_model=AuthUserPayload, summary="Verify JWT and return current user")
def get_me(claims: dict = Depends(get_current_auth_claims), db: Session = Depends(get_db)):
    """Validate Bearer JWT token and return the authenticated user's profile."""
    sub = claims.get("sub")
    role = claims.get("role")
    if role == "student":
        student = db.query(Student).filter(Student.student_id == sub).first()
        if not student:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Student account no longer exists.")
        return _build_student_payload(student, db)
    if role == "teacher":
        faculty = db.query(Faculty).filter(Faculty.faculty_id == sub).first()
        if not faculty:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Faculty account no longer exists.")
        return _build_faculty_payload(faculty)
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token role claim.")
