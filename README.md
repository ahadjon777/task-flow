# TASKFLOW

Topshiriqlarni boshqarish va ijro nazorati axborot tizimi.

## Arxitektura
- Backend: Python, Django 6.x, Django REST Framework
- Frontend: Vue 3, PrimeVue, Vite
- Desktop: Tauri (Windows 10/11, EXE/MSI)
- Ma'lumotlar bazasi: PostgreSQL 16
- Joylashtirish: Docker orqali markaziy server, tashkilotning lokal tarmog'i (LAN)

Tizimning kundalik ishlashi uchun internet talab qilinmaydi. Desktop mijozlar tashkilotning ichki tarmog'i orqali markaziy serverga ulanadi.

## Amalga oshirilgan qismlar
- Django backend, PostgreSQL va Docker konfiguratsiyasi.
- JWT autentifikatsiya, foydalanuvchilar va tashkiliy ierarxiya.
- Topshiriqlar, individual ijro holatlari, quyi topshiriqlar va tarix.
- Fayl biriktirish/yuklab olish hamda muddatni uzaytirish so'rovlari.
- Vue 3 + PrimeVue frontend: kirish, topshiriqlar paneli, topshiriq tafsiloti, ijro va tekshiruv amallari.

## Ishga tushirish

### 1. Backend va ma'lumotlar bazasi
Windows PowerShell'da loyiha ildizida:

```powershell
Copy-Item .env.example .env
# .env ichida DJANGO_SECRET_KEY va DB_PASSWORD qiymatlarini almashtiring
docker compose up --build -d
docker compose logs -f backend
```

API holati: http://localhost:8000/api/health/

### 2. Frontend
Yangi PowerShell oynasida:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Brauzer: http://localhost:5173/

Frontend .env faylidagi `VITE_API_BASE_URL` orqali backend manzilini oladi. Desktop klient yig'ilmasida bu manzil tashkilot serverining LAN IP manziliga o'zgartiriladi.

## Windows desktop (Tauri)

Desktop dasturini ishlab chiqish va Windows installer yig‘ish bo‘yicha talablar hamda buyruqlar: [frontend/src-tauri/README.md](frontend/src-tauri/README.md).

Login oynasida markaziy serverning LAN manzili kiritiladi. Masalan: `http://192.168.1.10:8000/api`.

## Test
GitHub Actions backend tekshiruvlari va frontend build jarayonlarini alohida bajaradi.

## Muhim
Hozirgi frontend — brauzerda ishlaydigan Vue ilovasi. Windows uchun tayyor EXE hali yig'ilmagan; keyingi bosqichda Tauri wrapper va Windows build qo'shiladi.