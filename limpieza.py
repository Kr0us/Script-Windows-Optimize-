import os
import sys
import shutil
import tempfile
from pathlib import Path
from datetime import datetime, timedelta

def readable_size(num_bytes: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(num_bytes)
    for u in units:
        if size < 1024 or u == units[-1]:
            return f"{size:.2f} {u}"
        size /= 1024

def get_dir_size(path: Path) -> int:
    total = 0
    try:
        for p in path.rglob("*"):
            try:
                if p.is_file():
                    total += p.stat().st_size
            except Exception:
                pass
    except Exception:
        pass
    return total

def safe_delete_path(p: Path, dry_run: bool = False) -> tuple[int, int, int]:
    deleted_files = 0
    deleted_dirs = 0
    bytes_freed = 0

    if not p.exists():
        return (0, 0, 0)

    if p.is_file() or p.is_symlink():
        try:
            size = p.stat().st_size
            if not dry_run:
                p.unlink(missing_ok=True)
            deleted_files += 1
            bytes_freed += size
        except Exception:
            pass
        return (deleted_files, deleted_dirs, bytes_freed)

    for child in sorted(p.rglob("*"), reverse=True):
        try:
            if child.is_file() or child.is_symlink():
                size = child.stat().st_size
                if not dry_run:
                    child.unlink(missing_ok=True)
                deleted_files += 1
                bytes_freed += size
            elif child.is_dir():
                if not dry_run:
                    try:
                        child.rmdir()
                        deleted_dirs += 1
                    except OSError:
                        pass
        except Exception:
            pass

    if not dry_run:
        try:
            p.rmdir()
            deleted_dirs += 1
        except OSError:
            pass

    return (deleted_files, deleted_dirs, bytes_freed)

def delete_older_than(path: Path, days: int, dry_run: bool = False) -> tuple[int, int, int]:
    if not path.exists():
        return (0, 0, 0)

    cutoff = datetime.now() - timedelta(days=days)

    deleted_files = 0
    deleted_dirs = 0
    bytes_freed = 0

    for p in sorted(path.rglob("*"), reverse=True):
        try:
            mtime = datetime.fromtimestamp(p.stat().st_mtime)
            if mtime > cutoff:
                continue

            if p.is_file() or p.is_symlink():
                size = p.stat().st_size
                if not dry_run:
                    p.unlink(missing_ok=True)
                deleted_files += 1
                bytes_freed += size
            elif p.is_dir():
                if not dry_run:
                    try:
                        p.rmdir()
                        deleted_dirs += 1
                    except OSError:
                        pass
        except Exception:
            pass

    return (deleted_files, deleted_dirs, bytes_freed)

def windows_targets() -> list[Path]:
    user = Path.home()
    local = Path(os.environ.get("LOCALAPPDATA", str(user / "AppData" / "Local")))
    roaming = Path(os.environ.get("APPDATA", str(user / "AppData" / "Roaming")))
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))

    # --- Brave cache paths ---
    brave_default = local / "BraveSoftware" / "Brave-Browser" / "User Data" / "Default"
    brave_targets = [
        brave_default / "Cache",
        brave_default / "Code Cache",
        brave_default / "GPUCache",
        # Si usas múltiples perfiles, también existe "Profile 1", "Profile 2", etc.
        # Puedes descomentar esto para limpiar todas las carpetas "Profile *" automáticamente:
        # (local / "BraveSoftware" / "Brave-Browser" / "User Data"),
    ]

    targets = [
        Path(tempfile.gettempdir()),
        user / "AppData" / "Local" / "Temp",
        windir / "Temp",
        user / "AppData" / "Local" / "CrashDumps",
        user / "AppData" / "Local" / "Microsoft" / "Windows" / "INetCache",
        # Otros navegadores (opcional)
        local / "Google" / "Chrome" / "User Data" / "Default" / "Cache",
        local / "Microsoft" / "Edge" / "User Data" / "Default" / "Cache",
        roaming / "Mozilla" / "Firefox" / "Profiles",
        # Brave
        *brave_targets,
    ]

    return targets

def empty_windows_recycle_bin(dry_run: bool = False) -> tuple[int, int, int]:
    total_files = total_dirs = total_bytes = 0
    system_drive = os.environ.get("SystemDrive", "C:")
    recycle = Path(system_drive) / "$Recycle.Bin"
    if recycle.exists():
        for sid_dir in recycle.iterdir():
            if sid_dir.is_dir():
                f, d, b = safe_delete_path(sid_dir, dry_run=dry_run)
                total_files += f
                total_dirs += d
                total_bytes += b
    return total_files, total_dirs, total_bytes

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Limpieza segura de temporales y cachés comunes (incluye Brave).")
    parser.add_argument("--dry-run", action="store_true", help="No borra nada, solo muestra lo que haría.")
    parser.add_argument("--days", type=int, default=0,
                        help="Si >0, borra solo archivos con más de X días en carpetas de cache.")
    args = parser.parse_args()

    if os.name != "nt":
        print("Este script está preparado principalmente para Windows (Brave en Windows).")
        print("Si quieres, te lo adapto a tu sistema (Linux/macOS).")
        sys.exit(1)

    targets = windows_targets()

    print("== Limpieza segura (Windows + Brave) ==")
    print("Modo:", "DRY RUN (simulación)" if args.dry_run else "BORRADO REAL")
    if args.days > 0:
        print(f"Regla extra: borrar solo elementos con más de {args.days} días (donde aplique).")
    print()

    grand_files = grand_dirs = 0
    grand_bytes = 0

    for t in targets:
        if not t.exists():
            continue

        # Firefox: limpiar solo cache2 dentro de perfiles
        if "Mozilla" in str(t) and "Profiles" in str(t):
            for profile in t.glob("*"):
                cache2 = profile / "cache2"
                if cache2.exists():
                    before = get_dir_size(cache2)
                    if args.days > 0:
                        f, d, b = delete_older_than(cache2, days=args.days, dry_run=args.dry_run)
                    else:
                        f, d, b = safe_delete_path(cache2, dry_run=args.dry_run)
                    print(f"[Firefox cache] {cache2} | antes~ {readable_size(before)} | liberado {readable_size(b)}")
                    grand_files += f; grand_dirs += d; grand_bytes += b
            continue

        before = get_dir_size(t)

        # En caches, si pasaste --days, se aplica
        if args.days > 0 and any(k in str(t).lower() for k in ["cache", "gpu", "code cache", "inetcache"]):
            f, d, b = delete_older_than(t, days=args.days, dry_run=args.dry_run)
        else:
            f, d, b = safe_delete_path(t, dry_run=args.dry_run)

        if f or d or b:
            print(f"[OK] {t} | antes~ {readable_size(before)} | liberado {readable_size(b)}")

        grand_files += f
        grand_dirs += d
        grand_bytes += b

    f, d, b = empty_windows_recycle_bin(dry_run=args.dry_run)
    if f or d or b:
        print(f"[Papelera] $Recycle.Bin | liberado {readable_size(b)}")
        grand_files += f; grand_dirs += d; grand_bytes += b

    print("\n== Resumen ==")
    print("Archivos eliminados:", grand_files)
    print("Carpetas eliminadas:", grand_dirs)
    print("Espacio liberado aprox:", readable_size(grand_bytes))
    print("Listo.")

if __name__ == "__main__":
    main()
