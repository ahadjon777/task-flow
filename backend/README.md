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
python manage.py makemigrations users tasks
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

API tekshiruv manzili: http://127.0.0.1:8000/api/health/

Django admin: http://127.0.0.1:8000/admin/

> Topshiriqlar moduli topshiriq yaratish, ijrochilarni biriktirish, bajarilish foizini yangilash, topshirish va bosqichma-bosqich tekshirishni qo‘llab-quvvatlaydi.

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
| GET/POST | `/api/tasks/` | Ko'rish / topshiriq yaratish va ijrochilarni biriktirish |
| GET | `/api/tasks/{id}/` | Topshiriq, ijrochilar va tarixini ko'rish |

Quyi topshiriq yaratishda `parent_task_id` yuboriladi. Yordamchi xodimning quyi topshirig‘ini tasdiqlagach, yuqori topshiriq rahbarning yakuniy tekshiruviga o‘tadi.
| POST | `/api/tasks/{id}/accept/` | Ijrochi topshiriqni qabul qiladi |
| POST | `/api/tasks/{id}/start/` | Ijrochi ishni boshlaydi |
| POST | `/api/tasks/{id}/progress/` | Ijrochi bajarilish foizini yangilaydi (1–99) |
| POST | `/api/tasks/{id}/submit/` | Ijrochi topshiriqni tekshiruvga yuboradi |
| POST | `/api/tasks/{id}/review/` | Topshiriqni bergan rahbar/yordamchi tasdiqlaydi yoki sabab bilan qaytaradi |

Rahbar va rahbar yordamchisi foydalanuvchilar ro'yxatida o'zidan pastdagi bo'ysunuvchilar zanjirini ko'radi. Oddiy xodim faqat o'zini ko'radi. Administrator barcha foydalanuvchilarni boshqaradi.

## Testlar

```powershell
python manage.py test apps.users apps.tasks
```


## Fayllar va muddat nazorati

- POST /api/tasks/{id}/attachments/ — topshiriqqa fayl biriktirish (PDF, Office, rasm, TXT, CSV; 20 MB gacha).
- GET /api/tasks/{id}/attachments/ — topshiriq fayllari ro‘yxati.
- GET /api/tasks/{id}/attachments/{attachment_id}/download/ — faylni autentifikatsiya orqali yuklab olish.
- POST /api/tasks/{id}/deadline-requests/ — ijrochi muddatni uzaytirishni so‘raydi.
- GET /api/tasks/{id}/deadline-requests/ — muddat so‘rovlari tarixi.
- POST /api/tasks/{id}/review-deadline/ — topshiriq beruvchi so‘rovni tasdiqlaydi yoki rad etadi. Tasdiqlangandagina muddat yangilanadi.
