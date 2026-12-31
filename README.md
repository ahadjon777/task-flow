# TASKFLOW

Topshiriqlarni boshqarish va ijro nazorati axborot tizimi.

## Arxitektura
- Backend: Python, Django 6.x, Django REST Framework, Django Channels
- Frontend: Vue 3, PrimeVue, Vite
- Desktop: Tauri 2 (Windows 10/11, EXE/MSI)
- Ma'lumotlar bazasi: PostgreSQL 16
- Real-time xabarlar: Redis + WebSocket
- Joylashtirish: Docker orqali markaziy server, tashkilotning lokal tarmog'i (LAN)

Tizimning kundalik ishlashi uchun internet talab qilinmaydi. Desktop mijozlar tashkilotning ichki tarmog'i orqali markaziy serverga ulanadi.

## Amalga oshirilgan qismlar
- Django backend, PostgreSQL, Redis va Docker konfiguratsiyasi.
- JWT autentifikatsiya, foydalanuvchilar va tashkiliy ierarxiya.
- Topshiriqlar, individual ijro holatlari, quyi topshiriqlar va tarix.
- Fayl biriktirish/yuklab olish hamda muddatni uzaytirish so'rovlari.
- Hisobotlar va foydalanuvchiga tegishli bildirishnomalar.
- Bildirishnomalarni WebSocket orqali real vaqt rejimida yetkazish; ulanish uzilganda REST orqali 60 soniyalik zaxira yangilash.
- Vue 3 + PrimeVue frontend: kirish, topshiriqlar paneli, topshiriq tafsiloti, ijro va tekshiruv amallari.
- Tauri 2 Windows desktop ilovasi va installer build workflow.

## Ishga tushirish

### 1. Backend, PostgreSQL va Redis
Windows PowerShell'da loyiha ildizida:

```powershell
Copy-Item .env.example .env
# .env ichida DJANGO_SECRET_KEY va DB_PASSWORD qiymatlarini almashtiring
docker compose up --build -d
docker compose logs -f backend
```

API holati: http://localhost:8000/api/health/

WebSocket manzili: ws://localhost:8000/ws/notifications/

WebSocket ulanishi JWT access token bilan tasdiqlanadi. Token URL query parametrida emas, WebSocket subprotocol orqali uzatiladi.

### 2. Frontend
Yangi PowerShell oynasida:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Brauzer: http://localhost:5173/

Frontend .env faylidagi `VITE_API_BASE_URL` orqali backend manzilini oladi. Desktop klientda markaziy serverning LAN manzili sozlanadi.

## Windows desktop (Tauri)

Desktop dasturini ishlab chiqish va Windows installer yig'ish bo'yicha ko'rsatmalar: [frontend/src-tauri/README.md](frontend/src-tauri/README.md).

## Test
GitHub Actions backend testlari, frontend build va Windows desktop build jarayonlarini alohida bajaradi.

## Muhim
Loyiha ishlab chiqish va tekshirish bosqichida. Ishlab chiqarish muhitiga o'tkazishdan oldin LAN ichida bir nechta kompyuter bilan integratsion sinov, xavfsizlik auditi, zaxira nusxa olish va tiklash sinovlari o'tkazilishi kerak.
