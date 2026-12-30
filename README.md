# TASKFLOW

Topshiriqlarni boshqarish va ijro nazorati axborot tizimi.

## Loyiha maqsadi

Tashkilot rahbari, rahbar yordamchilari va xodimlari o'rtasida topshiriqlarni elektron shaklda berish, taqsimlash, bajarish, tekshirish va ijrosini nazorat qilish.

## Arxitektura

- Backend: Python, Django 6.x, Django REST Framework
- Frontend: Vue 3, PrimeVue
- Desktop: Tauri (Windows 10/11, EXE/MSI)
- Ma'lumotlar bazasi: PostgreSQL
- Joylashtirish: Docker, tashkilotning lokal tarmog'i (LAN)

## Asosiy talablar

- Internetga doimiy ulanish talab qilinmaydi.
- Markaziy serverda yagona PostgreSQL bazasi ishlaydi.
- Bir nechta desktop mijoz bir vaqtda serverga ulanadi.
- Huquqlar foydalanuvchi roli va tashkiliy vakolatiga ko'ra belgilanadi.
- Topshiriqlar, tekshiruvlar va holat o'zgarishlari tarixi saqlanadi.
- Xodim topshiriqni topshirgach, rahbar yordamchisi tekshiradi; yakuniy tasdiq rahbar tomonidan beriladi.

## Ishlab chiqish bosqichlari

1. Django backend va konfiguratsiya
2. Foydalanuvchilar va tashkiliy tuzilma
3. Topshiriqlar, ijrochilar va guruhli taqsimlash
4. Bajarish, tekshirish va tasdiqlash jarayoni
5. Muddat nazorati va bildirishnomalar
6. Hisobotlar va eksport
7. Vue interfeysi va Tauri desktop yig'ilmasi
8. Docker orqali LAN serverga joylashtirish

Har bir bosqich alohida tekshiriladi va Git commit bilan saqlanadi.

## Docker orqali ishga tushirish

Windows PowerShell'da repozitoriya ildizida:

```powershell
Copy-Item backend/.env.example backend/.env
# backend/.env ichidagi DB_PASSWORD va DJANGO_SECRET_KEY qiymatlarini o'zgartiring
docker compose up --build -d
```

API: http://localhost:8000/api/health/ . To'xtatish: `docker compose down`. Ma'lumotlar bazasi volume ichida saqlanadi; `docker compose down -v` esa bazadagi ma'lumotlarni ham o'chiradi, shuning uchun ehtiyot bo'ling.
