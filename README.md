# 🧹 Windows Cleanup Script (Python)

Script en Python para realizar **limpieza segura de archivos temporales y caché**
en **Windows 10 / Windows 11**, incluyendo soporte para el navegador **Brave**.

El objetivo es liberar espacio en disco y mantener el sistema limpio sin
afectar archivos personales ni configuraciones importantes.

---

## 🚀 Características

- Limpieza de carpetas temporales de Windows
- Limpieza de caché de Brave:
  - Cache
  - Code Cache
  - GPUCache
- Eliminación de archivos de error (CrashDumps)
- Vaciado de la Papelera de reciclaje
- Modo seguro (*dry-run*) para simular antes de borrar
- Opción para eliminar solo archivos antiguos (por días)

---

## 🛡️ Seguridad

Este script **NO** elimina:
- Archivos personales
- Contraseñas
- Historial de navegación
- Favoritos
- Extensiones del navegador
- Configuraciones del sistema
- Registro de Windows

---

## 📋 Requisitos

- Windows 10 o Windows 11
- Python 3.9+
- Navegador Brave (opcional)
- Visual Studio Code (recomendado)

---

## ▶️ Uso
### Limpieza Real
python limpieza.py

### Limpieza conservadora (solo archivos antiguos)
python limpieza.py --days 30

### Simulación (recomendado)
```bash
python limpieza.py --dry-run



