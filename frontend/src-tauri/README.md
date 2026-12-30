# TaskFlow Windows desktop

## Talablar
- Windows 10/11 64-bit
- Node.js LTS va npm
- Rust stable (MSVC toolchain)
- Microsoft C++ Build Tools (MSVC)
- WebView2 Runtime

## Ishlab chiqish rejimi

PowerShell:

```powershell
cd frontend
npm install
npm run desktop:dev
```

## Windows installer yig‘ish

```powershell
cd frontend
npm install
npm run desktop:build
```

Installer fayllari `src-tauri/target/release/bundle/` ichida NSIS va MSI kataloglarida hosil bo‘ladi.

## Serverga ulanish
Ilova birinchi ochilganda login oynasida tashkilotning markaziy Django serveri manzili kiritiladi. Masalan:

`http://192.168.1.10:8000/api`

Bu manzil serverning haqiqiy LAN IP manzili bilan almashtiriladi. Har bir desktop mijoz shu serverga ulanadi; PostgreSQL faqat markaziy serverda ishlaydi.

## Eslatma
Installer ishlab chiqish kompyuterida yig‘iladi. Har bir xodim kompyuteriga alohida backend yoki ma’lumotlar bazasi o‘rnatilmaydi.


Desktop icon is maintained as `icons/taskflow.svg`. The Windows CI workflow generates the platform icon files with `npx tauri icon src-tauri/icons/taskflow.svg` before building the installers.
