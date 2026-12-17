import os
from datetime import datetime,timedelta,timezone
from fastapi import APIRouter,Depends,HTTPException,status,Request
from fastapi.security import OAuth2PasswordBearer,OAuth2PasswordRequestForm
from jose import jwt,JWTError
from pwdlib import PasswordHash
from pydantic import BaseModel,EmailStr
from sqlalchemy import String,DateTime,Text,select
from sqlalchemy.orm import Mapped,mapped_column,Session
from app.database import Base,engine,get_db
SECRET=os.getenv("JWT_SECRET")
if not SECRET: SECRET="INSECURE-LOCAL-ONLY-CHANGE-ME"
ALGORITHM="HS256";password_hash=PasswordHash.recommended();oauth2=OAuth2PasswordBearer(tokenUrl="/api/auth/token")
class User(Base):
 __tablename__="users"
 id:Mapped[int]=mapped_column(primary_key=True);email:Mapped[str]=mapped_column(String(255),unique=True,index=True);password_hash:Mapped[str]=mapped_column(String(512));role:Mapped[str]=mapped_column(String(30),default="viewer");active:Mapped[bool]=mapped_column(default=True)
class AuditEvent(Base):
 __tablename__="audit_events"
 id:Mapped[int]=mapped_column(primary_key=True);actor_email:Mapped[str]=mapped_column(String(255),default="anonymous");action:Mapped[str]=mapped_column(String(100));resource:Mapped[str]=mapped_column(String(255),default="");ip_address:Mapped[str]=mapped_column(String(80),default="");created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
Base.metadata.create_all(bind=engine)
router=APIRouter(prefix="/api/auth",tags=["authentication"])
class UserCreate(BaseModel): email:EmailStr;password:str;role:str="viewer"
def audit(db,actor,action,resource="",ip=""):
 db.add(AuditEvent(actor_email=actor,action=action,resource=resource,ip_address=ip));db.commit()
def current_user(token:str=Depends(oauth2),db:Session=Depends(get_db)):
 try: payload=jwt.decode(token,SECRET,algorithms=[ALGORITHM]);email=payload.get("sub")
 except JWTError: raise HTTPException(status_code=401,detail="Invalid token")
 user=db.scalar(select(User).where(User.email==email))
 if not user or not user.active:raise HTTPException(status_code=401,detail="Inactive or unknown user")
 return user
def require_roles(*roles):
 def check(user:User=Depends(current_user)):
  if user.role not in roles:raise HTTPException(status_code=403,detail="Insufficient role")
  return user
 return check
@router.post("/bootstrap")
def bootstrap(body:UserCreate,db:Session=Depends(get_db)):
 if os.getenv("ALLOW_BOOTSTRAP_ADMIN")!="true" or db.scalar(select(User.id)) is not None:raise HTTPException(status_code=403,detail="Bootstrap disabled or users already exist")
 if body.role!="admin":raise HTTPException(status_code=400,detail="First account must be admin")
 user=User(email=body.email,password_hash=password_hash.hash(body.password),role="admin");db.add(user);db.commit();audit(db,user.email,"bootstrap_admin","users");return {"created":True,"role":"admin"}
@router.post("/token")
def token(form:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
 user=db.scalar(select(User).where(User.email==form.username))
 if not user or not user.active or not password_hash.verify(form.password,user.password_hash):raise HTTPException(status_code=401,detail="Incorrect credentials")
 expires=datetime.now(timezone.utc)+timedelta(minutes=60);encoded=jwt.encode({"sub":user.email,"role":user.role,"exp":expires},SECRET,algorithm=ALGORITHM);audit(db,user.email,"login","auth");return {"access_token":encoded,"token_type":"bearer","expires_in":3600}
@router.post("/users")
def create_user(body:UserCreate,request:Request,admin:User=Depends(require_roles("admin")),db:Session=Depends(get_db)):
 if body.role not in {"admin","clinician","analyst","viewer"}:raise HTTPException(status_code=400,detail="Invalid role")
 if db.scalar(select(User).where(User.email==body.email)):raise HTTPException(status_code=409,detail="Email already exists")
 user=User(email=body.email,password_hash=password_hash.hash(body.password),role=body.role);db.add(user);db.commit();audit(db,admin.email,"create_user",body.email,request.client.host if request.client else "");return {"created":True,"email":user.email,"role":user.role}
@router.get("/me")
def me(user:User=Depends(current_user)):return {"email":user.email,"role":user.role}
