#!/usr/bin/env python3
"""Lanza publicar.py con espera hasta la hora fijada y lo vigila: si el proceso muere o no deja
la publicación hecha, lo relanza (sin esperar) hasta 3 veces. Un proceso en segundo plano que
desaparece sin avisar dejó una vez sin publicar a las 9:00.
Uso: python vigilar_publicacion.py --fecha F --tipo diario|noche|reel|mensual --hasta 09:00"""
import argparse, subprocess, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo
import agenda as ag

def hecho(fecha, tipo):
    """True si TODAS las publicaciones registradas (carrusel, stories, reel…) están en estado «publicado»
    y existe al menos la principal (carrusel / noche / reel)."""
    carpeta = ag.dir_dia(fecha, "finde" if tipo == "reel" else "mensual" if tipo == "mensual" else "felicitacion" if tipo == "felicitacion" else "diario")
    est = ag.cargar_estado(carpeta)
    pub = est.get("publicaciones", {})
    clave = {"diario": "carrusel", "noche": "noche", "reel": "reel", "mensual": "carrusel", "felicitacion": "feed"}[tipo]
    if not any(str(k).startswith(clave) for k in pub):
        return False
    for k, d in pub.items():
        if not isinstance(d, dict):
            continue
        for red, v in d.items():
            if isinstance(v, dict) and v.get("estado") != "publicado":
                return False
    return True

def _git(*a):
    return subprocess.run(["git", "-C", str(ag.RAIZ), *a], capture_output=True, text=True)

def adquirir_cierre(fecha, tipo, minutos=60):
    """Cierre entre sesiones (el 29/12 dos ejecuciones coincidieron a las 9:00 y duplicaron carrusel y stories): antes de publicar se
    «reclama» la publicación subiendo a main posts/F/<tipo>.publicando. Si otra sesión la reclamó hace menos de `minutos` min, no se publica.
    Devuelve True si esta ejecución puede publicar. Reclamar dos veces desde la misma sesión (mismo dueño) está permitido."""
    import socket, os, json
    carpeta = ag.dir_dia(fecha, "finde" if tipo == "reel" else "mensual" if tipo == "mensual" else "felicitacion" if tipo == "felicitacion" else "diario")
    f = carpeta / f"{tipo}.publicando"
    yo = socket.gethostname()  # un dueño por contenedor/sesión: los relanzamientos propios no se bloquean
    for _ in range(4):
        _git("pull", "--rebase", "--autostash", "origin", "main")
        if f.exists():
            try:
                d = json.loads(f.read_text())
            except Exception:
                d = {}
            edad = (time.time() - d.get("epoch", 0)) / 60
            if d.get("dueno") != yo and edad < minutos:
                print(f"AVISO: otra sesión ya reclamó {tipo} {fecha} hace {edad:.0f} min ({d.get('dueno')}); no publico.", flush=True)
                return False
        f.write_text(json.dumps({"dueno": yo, "epoch": time.time(), "ts": datetime.now(ZoneInfo('Europe/Madrid')).isoformat(timespec="seconds")}))
        rel = f.resolve().relative_to(ag.RAIZ).as_posix()
        _git("add", "-f", rel)
        c = _git("commit", "-m", f"reclamo de publicación {tipo} {fecha}", "--", rel)
        if c.returncode == 0 and _git("push", "origin", "HEAD:main").returncode == 0:
            return True
        if c.returncode == 0:  # push rechazado: otra sesión subió algo (quizá su reclamo): se deshace el commit propio y se vuelve a comprobar
            _git("reset", "--hard", "HEAD~1")
        else:
            f.unlink(missing_ok=True)
        time.sleep(3)
    print("AVISO: no se pudo reclamar la publicación (push rechazado 4 veces); no publico por precaución.", flush=True)
    return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", required=True); ap.add_argument("--tipo", required=True)
    ap.add_argument("--hasta", required=True)
    ap.add_argument("--sin-cierre", action="store_true", help="no comprueba el cierre entre sesiones")
    a = ap.parse_args()
    if not a.sin_cierre and not hecho(a.fecha, a.tipo) and not adquirir_cierre(a.fecha, a.tipo):
        return 3
    base = [sys.executable, "publicar.py", "--fecha", a.fecha, "--tipo", a.tipo]
    for intento in range(4):
        cmd = base + (["--esperar-hasta", a.hasta] if intento == 0 else [])
        print(f"[{datetime.now(ZoneInfo('Europe/Madrid')):%H:%M:%S}] intento {intento + 1}: {' '.join(cmd[2:])}", flush=True)
        rc = subprocess.run(cmd).returncode
        if hecho(a.fecha, a.tipo):
            print("OK: publicación completada", flush=True); return 0
        print(f"AVISO: publicar.py terminó (rc={rc}) sin dejar la publicación completa; reintento en 20 s", flush=True)
        time.sleep(20)
    print("ERROR: sin publicar tras 4 intentos; revisar a mano", flush=True)
    return 1

if __name__ == "__main__":
    sys.exit(main())
