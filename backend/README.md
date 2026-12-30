# TASKFLOW Backend

## Talablar

- Python 3.12 yoki undan yuqori
- PostgreSQL 16 yoki undan yuqori

## Windows PowerShell orqali ishga tushirish

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

`.env` faylida PostgreSQL ulanish ma'lumotlarini kiriting va PostgreSQL serverini ishga tushiring.

## Django buyruqlari

```powershell
python manage.py check
python manage.py makemigrations users
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

API tekshiruv manzili: http://127.0.0.1:8000/api/health/

Django admin: http://127.0.0.1:8000/admin/

> Hozirgi bosqichda foydalanuvchi modeli va backend konfiguratsiyasi tayyorlanmoqda. Biznes modullari keyingi bosqichlarda qo'shiladi.

## API manzillari

| Method | Endpoint | Vazifasi |
|---|---|---|
| POST | `/api/auth/token/` | Login, access va refresh JWT olish |
| POST | `/api/auth/token/refresh/` | Access tokenni yangilash |
| GET/PATCH | `/api/auth/me/` | Joriy foydalanuvchi profili |
| POST | `/api/auth/change-password/` | Foydalanuvchi o‘z parolini almashtiradi |
| POST | `/api/users/{id}/set-password/` | Administrator foydalanuvchi parolini tiklaydi |
| GET/POST | `/api/users/` | Foydalanuvchilar ro'yxati / yaratish (yaratish faqat admin) |
| GET/PUT/PATCH/DELETE | `/api/users/{id}/` | Foydalanuvchini ko'rish / boshqarish (o'zgartirish faqat admin) |
| GET | `/api/health/` | API holatini tekshirish |

Rahbar va rahbar yordamchisi foydalanuvchilar ro'yxatida o'zidan pastdagi bo'ysunuvchilar zanjirini ko'radi. Oddiy xodim faqat o'zini ko'radi. Administrator barcha foydalanuvchilarni boshqaradi.

## Testlar

```powershell
python manage.py test apps.users
```
