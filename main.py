import os
import time
from typing import List
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import bcrypt
import jwt
from dotenv import load_dotenv

# Tải cấu hình biến môi trường
load_dotenv()

app = FastAPI()
security = HTTPBearer()

# Lấy MEDCARE_SECRET_KEY từ file .env (hoặc dùng chuỗi mặc định nếu không có)
MEDCARE_SECRET_KEY = os.getenv("MEDCARE_SECRET_KEY", "default_medcare_secret_key")
ALGORITHM = "HS256"

# Cơ sở dữ liệu giả lập để lưu tài khoản nhân viên y tế
fake_db = {}

# Schema dữ liệu đầu vào cho Đăng ký
class RegisterRequest(BaseModel):
    username: str
    password: str
    role: str # Chỉ được phép truyền vào "doctor" hoặc "pharmacist"

# Schema dữ liệu đầu vào cho Đăng nhập
class LoginRequest(BaseModel):
    username: str
    password: str

# ----------------------------------------------------
# PHẦN 1: ĐĂNG KÝ TÀI KHOẢN NHÂN VIÊN Y TẾ
# ----------------------------------------------------
@app.post("/api/v1/medical/register")
def register(user: RegisterRequest):
    # Kiểm tra ràng buộc role
    if user.role not in ["doctor", "pharmacist"]:
        raise HTTPException(status_code=400, detail="Vai trò chỉ được phép là 'doctor' hoặc 'pharmacist'")
        
    if user.username in fake_db:
        raise HTTPException(status_code=400, detail="Tài khoản nhân viên y tế đã tồn tại")
    
    # Hash mật khẩu với bcrypt để tăng tính bảo mật
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(user.password.encode('utf-8'), salt)
    
    # Lưu vào DB
    fake_db[user.username] = {
        "username": user.username,
        "hashed_password": hashed_password,
        "role": user.role
    }
    
    return {"message": "Đăng ký thành công", "username": user.username, "role": user.role}

# ----------------------------------------------------
# PHẦN 2: ĐĂNG NHẬP & SO KHỚP MẬT KHẨU
# ----------------------------------------------------
@app.post("/api/v1/medical/login")
def login(user: LoginRequest):
    db_user = fake_db.get(user.username)
    
    # Nếu sai user hoặc sai mật khẩu => Báo lỗi chung chung 401 Unauthorized
    if not db_user or not bcrypt.checkpw(user.password.encode('utf-8'), db_user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thông tin đăng nhập không chính xác"
        )
    
    # ------------- PHẦN 3: THIẾT LẬP JWT CHỨA QUYỀN HẠN -------------
    current_time = int(time.time())
    # Yêu cầu bảo mật y tế: Token hết hạn sau đúng 20 phút (1200 giây)
    expire_time = current_time + (20 * 60) 
    
    # Thiết lập payload chứa role để phân quyền
    payload = {
        "sub": db_user["username"],
        "role": db_user["role"],
        "iat": current_time,
        "exp": expire_time
    }
    
    # Ký JWT bằng MEDCARE_SECRET_KEY
    token = jwt.encode(payload, MEDCARE_SECRET_KEY, algorithm=ALGORITHM)
    
    return {
        "access_token": token,
        "token_type": "bearer"
    }

# ----------------------------------------------------
# HÀM HỖ TRỢ: GIẢI MÃ TOKEN VÀ PHÂN QUYỀN (RBAC)
# ----------------------------------------------------
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, MEDCARE_SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên làm việc đã hết hạn. Vui lòng đăng nhập lại."
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chứng chỉ số không hợp lệ."
        )

# Hàm kiểm tra quyền hạn (Role-Checker)
def role_checker(allowed_roles: List[str]):
    def check_role(user: dict = Depends(get_current_user)):
        if user.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn không có quyền truy cập vào chức năng này"
            )
        return user
    return check_role

# ----------------------------------------------------
# PHẦN 4: API BẢO MẬT BỆNH ÁN (PROTECTED ROUTES)
# ----------------------------------------------------

# API Ký đơn thuốc (Chỉ dành cho Bác sĩ)
@app.post("/api/v1/prescriptions", dependencies=[Depends(role_checker(["doctor"]))])
def create_prescription():
    return {"message": "Ký đơn thuốc thành công. Hệ thống E-Prescription đã ghi nhận."}

# API Xem đơn thuốc (Dành cho cả Bác sĩ và Dược sĩ)
@app.get("/api/v1/prescriptions/view", dependencies=[Depends(role_checker(["doctor", "pharmacist"]))])
def view_prescriptions():
    return {"message": "Danh sách đơn thuốc chờ xử lý.", "data": []}
