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
