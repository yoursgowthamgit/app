from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import bcrypt
import csv
import io
from collections import defaultdict
import random

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'

# Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    role: str  # admin, faculty, student
    department: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    role: str
    department: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: User

class Department(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    code: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Course(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    code: str
    department: str
    semester: int
    section: str
    credits: int
    type: str  # theory, lab
    hours_per_week: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Faculty(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: EmailStr
    department: str
    max_hours_per_week: int = 20
    unavailable_slots: List[Dict[str, Any]] = []  # [{day, period}]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Classroom(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    room_number: str
    capacity: int
    type: str  # lecture_hall, lab, seminar_room
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TimetableEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    course_id: str
    course_name: str
    course_code: str
    faculty_id: str
    faculty_name: str
    classroom_id: str
    classroom_name: str
    day: str  # Monday, Tuesday, etc.
    period: int  # 1-8
    time_slot: str  # "09:00-10:00"
    department: str
    semester: int
    section: str

class Timetable(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    department: str
    semester: int
    section: Optional[str] = None
    entries: List[TimetableEntry] = []
    status: str = "draft"  # draft, published
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TimetableGenerate(BaseModel):
    department: str
    semester: int
    section: str
    name: str

class Notification(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    message: str
    type: str  # info, warning, update
    read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Helper Functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str, email: str, role: str) -> str:
    payload = {
        'user_id': user_id,
        'email': email,
        'role': role,
        'exp': datetime.now(timezone.utc) + timedelta(days=7)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({"id": payload['user_id']}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return User(**user)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid token")

# Timetable Generation Algorithm
def generate_time_slot(period: int) -> str:
    start_hour = 9 + (period - 1)
    end_hour = start_hour + 1
    return f"{start_hour:02d}:00-{end_hour:02d}:00"

async def generate_timetable(department: str, semester: int, section: str) -> List[TimetableEntry]:
    # Fetch courses for this department/semester/section
    courses = await db.courses.find({
        "department": department,
        "semester": semester,
        "section": section
    }, {"_id": 0}).to_list(1000)
    
    if not courses:
        raise HTTPException(status_code=404, detail="No courses found for this section")
    
    # Fetch all faculty and classrooms
    all_faculty = await db.faculty.find({"department": department}, {"_id": 0}).to_list(1000)
    all_classrooms = await db.classrooms.find({}, {"_id": 0}).to_list(1000)
    
    if not all_faculty or not all_classrooms:
        raise HTTPException(status_code=404, detail="Faculty or classrooms not found")
    
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    periods_per_day = 8
    
    entries = []
    
    # Track allocations
    faculty_schedule = defaultdict(set)  # {faculty_id: set((day, period))}
    classroom_schedule = defaultdict(set)  # {classroom_id: set((day, period))}
    section_schedule = set()  # set((day, period))
    
    # Allocate slots for each course
    for course in courses:
        hours_needed = course['hours_per_week']
        allocated = 0
        
        # Select a random faculty from the department
        faculty = random.choice(all_faculty)
        
        # Select appropriate classroom based on course type
        suitable_classrooms = [c for c in all_classrooms if c['type'] == ('lab' if course['type'] == 'lab' else 'lecture_hall')]
        if not suitable_classrooms:
            suitable_classrooms = all_classrooms
        
        # Try to allocate slots
        for day in days:
            if allocated >= hours_needed:
                break
            
            for period in range(1, periods_per_day + 1):
                if allocated >= hours_needed:
                    break
                
                slot = (day, period)
                
                # Check if faculty is available
                faculty_unavailable = any(
                    slot_info.get('day') == day and slot_info.get('period') == period
                    for slot_info in faculty.get('unavailable_slots', [])
                )
                
                if faculty_unavailable:
                    continue
                
                # Check conflicts
                if slot in faculty_schedule[faculty['id']]:
                    continue
                if slot in section_schedule:
                    continue
                
                # Find available classroom
                classroom = None
                for room in suitable_classrooms:
                    if slot not in classroom_schedule[room['id']]:
                        classroom = room
                        break
                
                if not classroom:
                    continue
                
                # Allocate slot
                entry = TimetableEntry(
                    course_id=course['id'],
                    course_name=course['name'],
                    course_code=course['code'],
                    faculty_id=faculty['id'],
                    faculty_name=faculty['name'],
                    classroom_id=classroom['id'],
                    classroom_name=classroom['room_number'],
                    day=day,
                    period=period,
                    time_slot=generate_time_slot(period),
                    department=department,
                    semester=semester,
                    section=section
                )
                
                entries.append(entry)
                faculty_schedule[faculty['id']].add(slot)
                classroom_schedule[classroom['id']].add(slot)
                section_schedule.add(slot)
                allocated += 1
    
    return entries

# Auth Routes
@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    # Check if user exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash password
    hashed_pw = hash_password(user_data.password)
    
    # Create user
    user = User(
        email=user_data.email,
        name=user_data.name,
        role=user_data.role,
        department=user_data.department
    )
    
    doc = user.model_dump()
    doc['password'] = hashed_pw
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.users.insert_one(doc)
    
    # Create token
    token = create_token(user.id, user.email, user.role)
    
    return TokenResponse(access_token=token, token_type="bearer", user=user)

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    user_doc = await db.users.find_one({"email": credentials.email})
    if not user_doc or not verify_password(credentials.password, user_doc['password']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    user = User(**{k: v for k, v in user_doc.items() if k != 'password'})
    token = create_token(user.id, user.email, user.role)
    
    return TokenResponse(access_token=token, token_type="bearer", user=user)

@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

# Department Routes
@api_router.post("/departments", response_model=Department)
async def create_department(dept: Department, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    doc = dept.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.departments.insert_one(doc)
    return dept

@api_router.get("/departments", response_model=List[Department])
async def get_departments(current_user: User = Depends(get_current_user)):
    depts = await db.departments.find({}, {"_id": 0}).to_list(1000)
    return depts

# Course Routes
@api_router.post("/courses/upload")
async def upload_courses(file: UploadFile = File(...), current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    content = await file.read()
    text = content.decode('utf-8')
    reader = csv.DictReader(io.StringIO(text))
    
    courses = []
    for row in reader:
        course = Course(
            name=row['name'],
            code=row['code'],
            department=row['department'],
            semester=int(row['semester']),
            section=row['section'],
            credits=int(row['credits']),
            type=row['type'],
            hours_per_week=int(row['hours_per_week'])
        )
        doc = course.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        courses.append(doc)
    
    if courses:
        await db.courses.insert_many(courses)
    
    return {"message": f"{len(courses)} courses uploaded successfully"}

@api_router.get("/courses", response_model=List[Course])
async def get_courses(current_user: User = Depends(get_current_user)):
    courses = await db.courses.find({}, {"_id": 0}).to_list(1000)
    return courses

# Faculty Routes
@api_router.post("/faculty/upload")
async def upload_faculty(file: UploadFile = File(...), current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    content = await file.read()
    text = content.decode('utf-8')
    reader = csv.DictReader(io.StringIO(text))
    
    faculty_list = []
    for row in reader:
        faculty = Faculty(
            name=row['name'],
            email=row['email'],
            department=row['department'],
            max_hours_per_week=int(row.get('max_hours_per_week', 20))
        )
        doc = faculty.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        faculty_list.append(doc)
    
    if faculty_list:
        await db.faculty.insert_many(faculty_list)
    
    return {"message": f"{len(faculty_list)} faculty members uploaded successfully"}

@api_router.get("/faculty", response_model=List[Faculty])
async def get_faculty(current_user: User = Depends(get_current_user)):
    faculty = await db.faculty.find({}, {"_id": 0}).to_list(1000)
    return faculty

@api_router.put("/faculty/{faculty_id}/unavailability")
async def update_unavailability(faculty_id: str, unavailable_slots: List[Dict[str, Any]], current_user: User = Depends(get_current_user)):
    result = await db.faculty.update_one(
        {"id": faculty_id},
        {"$set": {"unavailable_slots": unavailable_slots}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Faculty not found")
    
    return {"message": "Unavailability updated successfully"}

# Classroom Routes
@api_router.post("/classrooms/upload")
async def upload_classrooms(file: UploadFile = File(...), current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    content = await file.read()
    text = content.decode('utf-8')
    reader = csv.DictReader(io.StringIO(text))
    
    classrooms = []
    for row in reader:
        classroom = Classroom(
            name=row['name'],
            room_number=row['room_number'],
            capacity=int(row['capacity']),
            type=row['type']
        )
        doc = classroom.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        classrooms.append(doc)
    
    if classrooms:
        await db.classrooms.insert_many(classrooms)
    
    return {"message": f"{len(classrooms)} classrooms uploaded successfully"}

@api_router.get("/classrooms", response_model=List[Classroom])
async def get_classrooms(current_user: User = Depends(get_current_user)):
    classrooms = await db.classrooms.find({}, {"_id": 0}).to_list(1000)
    return classrooms

# Timetable Routes
@api_router.post("/timetables/generate", response_model=Timetable)
async def create_timetable(req: TimetableGenerate, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Generate timetable
    entries = await generate_timetable(req.department, req.semester, req.section)
    
    timetable = Timetable(
        name=req.name,
        department=req.department,
        semester=req.semester,
        section=req.section,
        entries=entries,
        status="draft"
    )
    
    doc = timetable.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    
    await db.timetables.insert_one(doc)
    
    return timetable

@api_router.get("/timetables", response_model=List[Timetable])
async def get_timetables(current_user: User = Depends(get_current_user)):
    if current_user.role == "admin":
        timetables = await db.timetables.find({}, {"_id": 0}).to_list(1000)
    elif current_user.role == "student" and current_user.department:
        timetables = await db.timetables.find({
            "department": current_user.department,
            "status": "published"
        }, {"_id": 0}).to_list(1000)
    else:
        timetables = []
    
    return timetables

@api_router.get("/timetables/{timetable_id}", response_model=Timetable)
async def get_timetable(timetable_id: str, current_user: User = Depends(get_current_user)):
    timetable = await db.timetables.find_one({"id": timetable_id}, {"_id": 0})
    if not timetable:
        raise HTTPException(status_code=404, detail="Timetable not found")
    return Timetable(**timetable)

@api_router.put("/timetables/{timetable_id}/publish")
async def publish_timetable(timetable_id: str, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.timetables.update_one(
        {"id": timetable_id},
        {"$set": {"status": "published", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Timetable not found")
    
    return {"message": "Timetable published successfully"}

@api_router.delete("/timetables/{timetable_id}")
async def delete_timetable(timetable_id: str, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.timetables.delete_one({"id": timetable_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Timetable not found")
    
    return {"message": "Timetable deleted successfully"}

# Faculty Dashboard - Get their schedule
@api_router.get("/faculty/my-schedule")
async def get_faculty_schedule(current_user: User = Depends(get_current_user)):
    if current_user.role != "faculty":
        raise HTTPException(status_code=403, detail="Faculty access required")
    
    # Find faculty record by email
    faculty = await db.faculty.find_one({"email": current_user.email}, {"_id": 0})
    if not faculty:
        # Return empty schedule if faculty record doesn't exist yet
        return {
            "faculty": {
                "name": current_user.name,
                "email": current_user.email,
                "department": current_user.department
            },
            "classes": []
        }
    
    # Get all published timetables and filter entries for this faculty
    timetables = await db.timetables.find({"status": "published"}, {"_id": 0}).to_list(1000)
    
    my_classes = []
    for tt in timetables:
        for entry in tt.get('entries', []):
            if entry.get('faculty_id') == faculty['id']:
                my_classes.append(entry)
    
    return {"faculty": faculty, "classes": my_classes}

# Notifications
@api_router.get("/notifications", response_model=List[Notification])
async def get_notifications(current_user: User = Depends(get_current_user)):
    notifications = await db.notifications.find(
        {"user_id": current_user.id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return notifications

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()