#!/usr/bin/env python3
"""Publica en Instagram (Graph API) y replica en la página de Facebook.

  python publicar.py --fecha AAAA-MM-DD --tipo diario|noche|finde|reel|mensual
  python publicar.py --diagnostico                  # comprueba token, límite de publicaciones y acceso a URLs
  python publicar.py --fecha F --marcar-revision    # el agente confirma que ha recomprobado las fuentes antes de publicar

MODO=borrador (por defecto): prepara y muestra lo que haría, sin llamar a la API de publicación ni subir nada.
MODO=publicar: publica. Lo que estado.json marca como "publicado" no se repite.
Tokens: META_TOKEN puede ser una variable normal o un 'Secreto de red' inyectado por el proxy (la sesión no lo ve):
en ese caso las peticiones se envían igualmente a graph.facebook.com sin access_token explícito.
"""
import argparse
import json
import re
import subprocess
import sys
import time

import requests

import agenda as ag
import cuota
import notificar

HOST = "https://graph.facebook.com"
VERSION = ag.secreto("GRAPH_VERSION") or "v23.0"
CODIGOS_TEMPORALES = {1, 2, 4, 17, 32, 341, 368, 613}


class ErrorAPI(Exception):
    def __init__(self, msg, codigo=None, temporal=False):
        super().__init__(msg)
        self.codigo, self.temporal = codigo, temporal


# ---------------------------------------------------------------- capa HTTP
MIN_COBERTURA_WEB = 0.9  # parte de las fuentes «via: web» + búsquedas de descubrimiento que hay que haber leído antes de publicar


LIMITES_CAPTION_IG = {"caracteres": 2200, "hashtags": 30, "menciones": 20}  # límites de Instagram (error 36004/2207010 si se superan)


def problemas_caption(texto):
    """Comprueba el caption contra los límites de Instagram. Cuenta en UTF-16 (los emojis valen 2), que es lo prudente."""
    import re
    n = len(texto.encode("utf-16-le")) // 2
    tags = len(re.findall(r"#\w", texto))
    ments = len(set(re.findall(r"@([\w.]+)", texto)))
    L = LIMITES_CAPTION_IG
    out = []
    if n > L["caracteres"]:
        out.append(f"{n} caracteres (máximo {L['caracteres']}; sobran {n - L['caracteres']})")
    if tags > L["hashtags"]:
        out.append(f"{tags} hashtags (máximo {L['hashtags']})")
    if ments > L["menciones"]:
        out.append(f"{ments} menciones @ distintas (máximo {L['menciones']})")
    return out


def cobertura_web(carpeta, estado):
    """(ok, faltan, total): compara consultas_web de candidatos.json con estado.json → fuentes_leidas."""
    cand = ag.cargar_json(carpeta / "candidatos.json", {}) or {}
    requeridas = [q.get("fuente") for q in cand.get("consultas_web", []) if q.get("fuente")]
    if not requeridas:
        return True, [], 0
    leidas = {str(x).strip().lower() for x in (estado.get("fuentes_leidas") or [])}
    faltan = [n for n in requeridas if n.strip().lower() not in leidas]
    return (len(requeridas) - len(faltan)) / len(requeridas) >= MIN_COBERTURA_WEB, faltan, len(requeridas)


_TOKEN_PAGINA = {}


def token_pagina():
    """Si META_TOKEN es un token de USUARIO (con permisos de la página), Facebook exige un token de PÁGINA para publicar
    en ella («must be posted to a page as the page itself», #200). Se pide a Meta con el token de usuario, se guarda
    solo en memoria y se usa únicamente en las rutas de la página. Si META_TOKEN ya es de página, devuelve None."""
    if "t" not in _TOKEN_PAGINA:
        _TOKEN_PAGINA["t"] = None
        page = ag.secreto("FB_PAGE_ID")
        try:
            _TOKEN_PAGINA["t"] = api("GET", page, reintentos=1, fields="access_token").get("access_token") if page else None
        except ErrorAPI:
            pass
    return _TOKEN_PAGINA["t"]


def api(metodo, ruta, reintentos=4, **params):
    """Llamada a la Graph API con reintentos y espera exponencial ante errores temporales.
    El token (META_TOKEN) se envía como cabecera Bearer solo si es visible; si no, lo añade el proxy del entorno."""
    cab = {}
    tok = ag.secreto("META_TOKEN")
    if tok:
        cab["Authorization"] = f"Bearer {tok}"
    url = ruta if ruta.startswith("http") else f"{HOST}/{VERSION}/{ruta.lstrip('/')}"
    params = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items() if v is not None}
    page = ag.secreto("FB_PAGE_ID")
    if page and not ruta.startswith("http") and ruta.lstrip("/").startswith(f"{page}/") and "access_token" not in params:
        tp = token_pagina()
        if tp:
            params["access_token"] = tp
    for i in range(reintentos + 1):
        try:
            r = requests.request(metodo, url, headers=cab, **({"params": params} if metodo == "GET" else {"data": params}), timeout=90)
            datos = r.json() if r.content else {}
            cuota.registrar(r.headers.get("X-App-Usage"))
        except (requests.RequestException, ValueError) as e:
            if i < reintentos:
                time.sleep(2 ** (i + 1)); continue
            raise ErrorAPI(f"red: {e}", temporal=True)
        if "error" not in datos:
            return datos
        err = datos["error"]
        if err.get("code") == 4:  # límite de la app: reintentar a martillazos lo empeora. Se anota el bloqueo y se sale
            cuota.registrar_bloqueo()
            raise ErrorAPI(f"{err.get('message')} (code 4/{err.get('error_subcode')})", 4, True)
        temporal = err.get("is_transient") or err.get("code") in CODIGOS_TEMPORALES or r.status_code >= 500
        if temporal and i < reintentos:
            time.sleep(2 ** (i + 1)); continue
        raise ErrorAPI(f"{err.get('message')} (code {err.get('code')}/{err.get('error_subcode')})", err.get("code"), temporal)


# ---------------------------------------------------------------- token y límites
def comprobar_token():
    """debug_token si el token es visible; si lo inyecta el proxy, se valida con una lectura /me."""
    tok = ag.secreto("META_TOKEN")
    try:
        if tok:
            d = api("GET", "debug_token", input_token=tok)["data"]
            if not d.get("is_valid"):
                return False, f"debug_token: no válido ({d.get('error', {}).get('message', '')})", d
            return True, "token válido", d
        d = api("GET", "me", fields="id,name")
        return True, f"token inyectado por proxy; /me -> {d.get('name')}", d
    except ErrorAPI as e:
        return False, str(e), {}


def limite_publicaciones():
    d = api("GET", f"{ag.secreto('IG_USER_ID')}/content_publishing_limit", fields="config,quota_usage")
    fila = (d.get("data") or [{}])[0]
    return fila.get("quota_usage", 0), (fila.get("config") or {}).get("quota_total", 100)


# ---------------------------------------------------------------- URLs públicas (raw.githubusercontent.com)
def repo_github():
    r = ag.secreto("GITHUB_REPO")
    if r:
        return r
    url = subprocess.run(["git", "-C", str(ag.RAIZ), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
    m = re.search(r"github\.com[:/]+([^/]+/[^/.]+)", url)
    return m.group(1) if m else ag.salir("No se puede deducir GITHUB_REPO")


def url_publica(ruta):
    rel = ruta.resolve().relative_to(ag.RAIZ).as_posix()
    return f"https://raw.githubusercontent.com/{repo_github()}/main/{rel}"


def subir_a_main(carpeta, fecha):
    """Commit y push de la carpeta del día a main (repo público)."""
    rel = carpeta.resolve().relative_to(ag.RAIZ).as_posix()
    g = lambda *a: subprocess.run(["git", "-C", str(ag.RAIZ), *a], capture_output=True, text=True)
    g("add", "-f", rel)
    if g("diff", "--cached", "--quiet", "--", rel).returncode != 0:
        c = g("commit", "-m", f"posts {fecha}: imágenes y vídeo para publicar")
        if c.returncode:
            raise ErrorAPI(f"git commit: {c.stderr[-300:]}")
    for i in range(4):
        p = g("push", "origin", "HEAD:main")
        if p.returncode == 0:
            return
        time.sleep(2 ** (i + 1))
    raise ErrorAPI(f"git push a main falló: {p.stderr[-300:]}")


def esperar_200(url, intentos=30):
    for _ in range(intentos):
        try:
            if requests.head(url, timeout=15, allow_redirects=True).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(6)
    raise ErrorAPI(f"La URL pública no responde 200: {url}")


# ---------------------------------------------------------------- Instagram
def ig_esperar(cid, intentos=60, pausa=5):
    for _ in range(intentos):
        s = api("GET", cid, fields="status_code,status")
        if s.get("status_code") == "FINISHED":
            return
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise ErrorAPI(f"contenedor {cid}: {s.get('status_code')} {s.get('status')}")
        time.sleep(pausa)
    raise ErrorAPI(f"contenedor {cid}: tiempo de espera agotado")


def ig_publicar(cid):
    ig = ag.secreto("IG_USER_ID")
    r = api("POST", f"{ig}/media_publish", creation_id=cid)
    perma = api("GET", r["id"], fields="permalink").get("permalink")
    return r["id"], perma


def ig_comentar(media_id, texto):
    """Primer comentario de la cuenta en su propia publicación (pregunta + lista rápida). La API no permite fijarlo; un fallo no impide nada."""
    try:
        return api("POST", f"{media_id}/comments", message=texto)["id"]
    except ErrorAPI as e:
        print(f"AVISO: no se pudo publicar el primer comentario ({e})")


LOCATION_CADIZ = "107993639228077"  # página de lugar «Cádiz» (ID de Facebook Places según Wikidata P1997; la API de Instagram lo acepta como location_id)


def _extras_contenedor(colaboradores):
    """Parámetros opcionales del contenedor: colaboradores invitados (máx. 3) y ubicación (IG_LOCATION_ID = id de la página de lugar de Cádiz)."""
    extra = {}
    if colaboradores:
        extra["collaborators"] = colaboradores[:3]
    loc = ag.secreto("IG_LOCATION_ID") or LOCATION_CADIZ
    if loc:
        extra["location_id"] = loc
    return extra


def ig_carrusel(urls, alts, caption, etiquetas_por_slide=None, colaboradores=None, comentario=None):
    """Carrusel de Instagram. etiquetas_por_slide: lista (una por diapositiva) de usuarios a etiquetar con user_tags (perfiles verificados).
    Si Meta rechaza o invalida el contenedor con colaboradores/ubicación (a veces devuelve id «0» y deja inservibles las diapositivas),
    se vuelven a crear las diapositivas y se prueba solo con ubicación y, por último, sin extras."""
    import etiquetas as et
    ig = ag.secreto("IG_USER_ID")

    # Instagram invalida el carrusel (id «0») si suma demasiadas etiquetas entre todas las diapositivas: tope total 25, recortando la portada primero
    etiquetas_por_slide = [list(t or []) for t in (etiquetas_por_slide or [[]] * len(urls))]
    exceso = sum(len(t) for t in etiquetas_por_slide) - 25
    if exceso > 0 and etiquetas_por_slide:
        etiquetas_por_slide[0] = etiquetas_por_slide[0][:max(0, len(etiquetas_por_slide[0]) - exceso)]

    def crear_hijos():
        hijos = []
        for i, (u, alt) in enumerate(zip(urls, alts)):
            tags = et.posiciones((etiquetas_por_slide or [[]] * len(urls))[i]) if etiquetas_por_slide and etiquetas_por_slide[i] else None
            try:
                c = api("POST", f"{ig}/media", image_url=u, is_carousel_item="true", alt_text=alt[:1000], user_tags=tags)["id"]
            except ErrorAPI as e:
                if not tags:
                    raise
                print(f"AVISO: diapositiva {i + 1} sin etiquetas ({e})")  # una etiqueta rechazada no debe impedir publicar
                c = api("POST", f"{ig}/media", image_url=u, is_carousel_item="true", alt_text=alt[:1000])["id"]
            ig_esperar(c)
            hijos.append(c)
        return hijos

    extra = _extras_contenedor(colaboradores)
    intentos = [extra] + ([{k: v for k, v in extra.items() if k != "collaborators"}] if "collaborators" in extra else []) + ([{}] if extra else [])
    padre = None
    for k, ex in enumerate(intentos):
        try:
            hijos = crear_hijos()
            cand = api("POST", f"{ig}/media", media_type="CAROUSEL", children=",".join(hijos), caption=caption, **ex)["id"]
            if str(cand) in ("", "0", "None"):
                raise ErrorAPI(f"id de contenedor inválido ({cand})")
            ig_esperar(cand)
            padre = cand
            break
        except ErrorAPI as e:
            if k == len(intentos) - 1:
                raise
            print(f"AVISO: carrusel sin {'colaboradores' if 'collaborators' in ex else 'colaboradores/ubicación'} ({e})")
    res = ig_publicar(padre)
    if comentario:
        ig_comentar(res[0], comentario)
    return res


def ig_foto(url, caption, alt=""):
    """Publicación de una sola imagen en el feed (felicitaciones especiales). Ubicación «Cádiz»; si Meta la rechaza, se publica sin ella."""
    ig = ag.secreto("IG_USER_ID")
    extra = _extras_contenedor(None)
    try:
        c = api("POST", f"{ig}/media", image_url=url, caption=caption, alt_text=alt[:1000], **extra)["id"]
    except ErrorAPI as e:
        if not extra:
            raise
        print(f"AVISO: foto sin ubicación ({e})")
        c = api("POST", f"{ig}/media", image_url=url, caption=caption, alt_text=alt[:1000])["id"]
    ig_esperar(c)
    return ig_publicar(c)


def ig_story(url):
    ig = ag.secreto("IG_USER_ID")
    c = api("POST", f"{ig}/media", media_type="STORIES", image_url=url)["id"]
    ig_esperar(c)
    return ig_publicar(c)


def ig_reel(url, caption, cover=None, etiquetas=None, colaboradores=None):
    """cover = URL pública de la portada del reel (reel/portada.png): formato propio, distinto del resto de publicaciones.
    etiquetas = usuarios verificados a etiquetar (user_tags de reels: solo usernames, sin coordenadas; máx. 20)."""
    ig = ag.secreto("IG_USER_ID")
    tags = [{"username": u} for u in (etiquetas or [])[:20]] or None
    extra = _extras_contenedor(colaboradores)
    try:
        c = api("POST", f"{ig}/media", media_type="REELS", video_url=url, caption=caption, share_to_feed="true", cover_url=cover, user_tags=tags, **extra)["id"]
    except ErrorAPI as e:
        if not (tags or extra):
            raise
        print(f"AVISO: reel sin etiquetas/colaboradores/ubicación ({e})")  # un parámetro opcional rechazado no debe impedir publicar
        c = api("POST", f"{ig}/media", media_type="REELS", video_url=url, caption=caption, share_to_feed="true", cover_url=cover)["id"]
    ig_esperar(c, intentos=120, pausa=5)
    return ig_publicar(c)


# ---------------------------------------------------------------- Facebook (página)
def fb_carrusel(urls, caption):
    page = ag.secreto("FB_PAGE_ID")
    ids = [api("POST", f"{page}/photos", url=u, published="false")["id"] for u in urls]
    attached = {f"attached_media[{i}]": {"media_fbid": x} for i, x in enumerate(ids)}
    r = api("POST", f"{page}/feed", message=caption, **attached)
    return r["id"]


def fb_foto(url, caption):
    page = ag.secreto("FB_PAGE_ID")
    r = api("POST", f"{page}/photos", url=url, caption=caption)
    return r.get("post_id") or r.get("id")


def fb_story(url):
    page = ag.secreto("FB_PAGE_ID")
    foto = api("POST", f"{page}/photos", url=url, published="false")["id"]
    return api("POST", f"{page}/photo_stories", photo_id=foto).get("post_id")


def fb_reel(url, caption):
    page = ag.secreto("FB_PAGE_ID")
    tok = ag.secreto("META_TOKEN")
    if not tok:
        # Con el token inyectado por el proxy (secreto de red) solo se autentica graph.facebook.com; la subida de reels va a
        # rupload.facebook.com (sin token). Alternativa autenticada: vídeo por URL en /videos (Facebook lo trata como vídeo vertical corto).
        return api("POST", f"{page}/videos", file_url=url, description=caption)["id"]
    ini = api("POST", f"{page}/video_reels", upload_phase="start")
    cab = {"file_url": url, "Authorization": f"OAuth {tok}"}
    r = requests.post(ini["upload_url"], headers=cab, timeout=300)
    if r.status_code >= 300:
        raise ErrorAPI(f"subida de reel a Facebook: {r.status_code} {r.text[:200]}")
    api("POST", f"{page}/video_reels", video_id=ini["video_id"], upload_phase="finish", video_state="PUBLISHED", description=caption)
    return ini["video_id"]


# ---------------------------------------------------------------- orquestación
def carpetas(fecha, tipo):
    sub = {"finde": "finde", "reel": "finde", "mensual": "mensual", "felicitacion": "felicitacion"}.get(tipo)
    return ag.dir_dia(fecha, sub)


def intentar(estado, clave, plataforma, fn, *a):
    """Ejecuta una publicación idempotente y deja el resultado (o el error claro) en estado.json."""
    if ag.ya_publicado(estado, clave, plataforma):
        print(f"  {clave}/{plataforma}: ya publicado, se omite")
        return True
    try:
        try:
            res = fn(*a)
        except ErrorAPI as e:
            if e.codigo != 4:
                raise
            print(f"  {clave}/{plataforma}: límite de la app de Meta (#4); espero a que baje la cuota y reintento una vez")
            cuota.esperar_para_publicar(20, log=print)
            res = fn(*a)
        ag.anotar(estado, clave, plataforma, estado="publicado", resultado=res)
        print(f"  {clave}/{plataforma}: publicado")
        return True
    except ErrorAPI as e:
        ag.anotar(estado, clave, plataforma, estado="error", error=str(e), temporal=e.temporal)
        ag.log_estado(estado, f"ERROR {clave}/{plataforma}: {e}")
        print(f"  {clave}/{plataforma}: ERROR {e}", file=sys.stderr)
        return False


def esperar_hora(hhmm):
    """Bloquea hasta HH:MM (Europe/Madrid) para publicar en punto; si ya pasó, sigue (máx. 150 min de espera)."""
    if not hhmm:
        return
    h, m = map(int, hhmm.split(":"))
    objetivo = ag.ahora().replace(hour=h, minute=m, second=0, microsecond=0)
    falta = (objetivo - ag.ahora()).total_seconds()
    if 0 < falta <= 150 * 60:
        print(f"Esperando {int(falta)} s hasta las {hhmm}")
        time.sleep(falta)


PRUEBA = False  # --prueba: solo Instagram, sin revisión ni registro de estado (no interfiere con la publicación real del día)


def publicar_felicitacion(fecha, esperar=None):
    """Publicaciones especiales de felicitación (Navidad, Año Nuevo; decisión del titular, 24/12/2026): una imagen de feed + una story,
    en Instagram y Facebook, a la hora indicada. Carpeta posts/F/felicitacion/ con feed.png, story.png y caption.txt (alt opcional en alt.txt)."""
    carpeta = carpetas(fecha, "felicitacion")
    estado = ag.cargar_estado(carpeta)
    if not (estado.get("revision_final") or {}).get("hecha"):
        ag.salir("Falta la revisión final (--marcar-revision --tipo felicitacion) antes de publicar la felicitación.")
    caption = (carpeta / "caption.txt").read_text(encoding="utf-8") if (carpeta / "caption.txt").exists() else ag.salir(f"Falta {carpeta/'caption.txt'}")
    alt = (carpeta / "alt.txt").read_text(encoding="utf-8").strip() if (carpeta / "alt.txt").exists() else "Felicitación de Planes en Cádiz"
    publicando = ag.modo() == "publicar"
    print(f"MODO={ag.modo()} · felicitacion · {fecha}")
    plan = [{"clave": "feed", "archivos": [carpeta / "feed.png"], "ig": lambda urls: ig_foto(urls[0], caption, alt), "fb": lambda urls: fb_foto(urls[0], caption)},
            {"clave": "story", "archivos": [carpeta / "story.png"], "ig": lambda urls: ig_story(urls[0]), "fb": lambda urls: fb_story(urls[0])}]
    if not publicando:
        for p in plan:
            print(f"  [borrador] {p['clave']}")
        return
    ok, msg, _ = comprobar_token()
    if not ok:
        notificar.enviar("Token de Meta no válido: no se ha publicado nada", f"{msg}\n\n{notificar.INSTRUCCIONES_TOKEN}", clave="token-invalido")
        ag.salir(f"Token no válido: {msg}")
    cuota.esperar_para_publicar(30, log=print)
    uso, total = limite_publicaciones()
    if uso + 4 > total:
        notificar.enviar("Límite de publicaciones de 24 h cerca/superado", f"Uso {uso}/{total}, felicitación sin publicar.", clave="limite-24h")
        ag.salir("Límite de publicaciones insuficiente")
    subir_a_main(carpeta, fecha)
    for p in plan:
        for a_ in p["archivos"]:
            esperar_200(url_publica(a_))
    esperar_hora(esperar)
    fallos = []
    for p in plan:
        urls = [url_publica(a_) for a_ in p["archivos"]]
        ok_ig = intentar(estado, p["clave"], "instagram", p["ig"], urls)
        ok_fb = intentar(estado, p["clave"], "facebook", p["fb"], urls)
        ag.guardar_estado(carpeta, estado)
        if not (ok_ig and ok_fb):
            fallos.append(p["clave"])
    estado["ultima_ejecucion"] = ag.ahora().isoformat(timespec="seconds")
    ag.guardar_estado(carpeta, estado)
    if fallos:
        notificar.enviar(f"Fallo al publicar (felicitación {fecha})", "Fallos: " + ", ".join(fallos) + "\nDetalle en " + str(carpeta / "estado.json"), clave=f"fallo-felicitacion-{fecha}")


def publicar(fecha, tipo, esperar=None):
    if tipo == "felicitacion":
        return publicar_felicitacion(fecha, esperar)
    carpeta = carpetas(fecha, tipo)
    estado = {} if PRUEBA else ag.cargar_estado(carpeta)
    man = ag.cargar_json(carpeta / "manifiesto.json")
    if not man and tipo != "reel":
        ag.salir(f"No hay manifiesto en {carpeta}: ejecuta render.py antes (o hay 0 eventos verificados: ver estado.json).", 0)
    datos = ag.cargar_eventos(carpeta)
    validos = ag.eventos_validos(datos.get("eventos", []))
    if len(validos) < ag.MIN_EVENTOS:
        ag.log_estado(estado, f"{tipo}: 0 eventos verificados, no hay nada que publicar (revisar: regla 9 exige publicar todos los días)")
        ag.guardar_estado(carpeta, estado)
        notificar.enviar(f"Sin eventos verificados para publicar ({tipo} {fecha})", "Regla 9: hay que publicar todos los días. Completa eventos.json (eventos o relleno «Siempre abierto») y vuelve a lanzar render y publicar.", clave=f"sin-eventos-{tipo}-{fecha}"); return print("0 eventos verificados: no hay nada que publicar (aviso enviado).")
    if tipo in ("diario", "mensual", "reel") and not PRUEBA:
        import etiquetas as et
        et.auditar(validos, fecha)  # las entidades sin perfil se anotan en registros/etiquetas-pendientes.json (sin correo: es un aviso interno)
    if not PRUEBA and not (estado.get("revision_final") or {}).get("hecha"):
        ag.salir("Falta la revisión final de fuentes (cancelaciones/cambios de hora). Ejecuta --marcar-revision tras comprobarlas.")

    publicando = ag.modo() == "publicar"
    print(f"MODO={ag.modo()} · {tipo} · {fecha} · {len(validos)} eventos")
    if publicando:
        ok, msg, _ = comprobar_token()
        if not ok and "(#4)" in msg:  # límite de la app, NO token inválido: se espera a que baje la cuota y se vuelve a comprobar
            print("Límite de cuota (#4): espero a que baje antes de publicar")
            cuota.registrar_bloqueo()
            cuota.esperar_para_publicar(30, log=print)
            ok, msg, _ = comprobar_token()
        if not ok and "(#4)" in msg:
            ag.log_estado(estado, f"cuota de Meta agotada (#4): se reintenta más tarde; {msg}")
            ag.guardar_estado(carpeta, estado)
            ag.salir(f"Cuota de Meta agotada (#4), sin publicar: {msg}")
        if not ok:
            notificar.enviar("Token de Meta no válido: no se ha publicado nada", f"{msg}\n\n{notificar.INSTRUCCIONES_TOKEN}", clave="token-invalido")
            ag.log_estado(estado, f"token inválido: {msg}")
            ag.guardar_estado(carpeta, estado)
            ag.salir(f"Token no válido: {msg}")
        cuota.esperar_para_publicar(30, log=print)  # cuota de la app de Meta (X-App-Usage): publicar tiene prioridad, espera si está >80 %
        uso, total = limite_publicaciones()
        estado["limite_publicaciones"] = {"uso": uso, "total": total, "ts": ag.ahora().isoformat(timespec="seconds")}
        necesarias = len((man or {}).get("stories", [])) + len((man or {}).get("noche", [])) + 2
        if uso + necesarias > total:
            notificar.enviar("Límite de publicaciones de 24 h cerca/superado", f"Uso {uso}/{total}, se necesitan ~{necesarias}. Nada publicado.", clave="limite-24h")
            ag.guardar_estado(carpeta, estado)
            ag.salir("Límite de publicaciones insuficiente")
        if uso >= 0.8 * total:
            notificar.enviar("Se acerca el límite de publicaciones de 24 h", f"Uso {uso}/{total}", clave="limite-24h-cerca")

    plan = construir_plan(carpeta, tipo, man, validos, fecha)
    if not publicando:
        for p in plan:
            print(f"  [borrador] {p['clave']}: {len(p['archivos'])} archivo(s)")
        ag.log_estado(estado, f"borrador {tipo}: {len(plan)} publicaciones preparadas, nada publicado")
        ag.guardar_estado(carpeta, estado)
        return

    subir_a_main(carpeta, fecha)
    previas = []
    for p in plan:  # todo el material ya responde 200 ANTES de la hora de publicación
        try:
            for a_ in p["archivos"]:
                esperar_200(url_publica(a_))
        except ErrorAPI as e:
            previas.append(f"{p['clave']}: {e}")
    esperar_hora(esperar)
    fallos = list(previas)
    carrusel_ok = True
    for p in plan:
        if p["clave"].startswith("stories") and tipo == "diario" and not carrusel_ok:
            ag.log_estado(estado, f"{p['clave']} omitida: falló el carrusel")
            continue
        urls = [url_publica(a) for a in p["archivos"]]
        if any(p["clave"] in x for x in previas):
            ag.log_estado(estado, f"{p['clave']} omitida: material no accesible")
            if p["clave"] == "carrusel":
                carrusel_ok = False
            continue
        ok_ig = intentar(estado, p["clave"], "instagram", p["ig"], urls)
        ok_fb = True if PRUEBA else intentar(estado, p["clave"], "facebook", p["fb"], urls)
        ag.guardar_estado(carpeta, estado)
        if p["clave"] == "carrusel" and not ok_ig:
            carrusel_ok = False
        if not (ok_ig and ok_fb):
            fallos.append(p["clave"])
    estado["ultima_ejecucion"] = ag.ahora().isoformat(timespec="seconds")
    ag.guardar_estado(carpeta, estado)
    if fallos:
        notificar.enviar(f"Fallo al publicar ({tipo} {fecha})", "Fallos: " + ", ".join(fallos) + "\nDetalle en " + str(carpeta / "estado.json"), clave=f"fallo-{tipo}-{fecha}")


def republicar_stories(fecha, seleccion="auto"):
    """Vuelve a publicar stories ya publicadas (p. ej. tras corregir un fallo de diseño) desde una carpeta nueva `stories_v2/` (ruta distinta: así no sirve
    una copia en caché de la imagen antigua). `seleccion` = «auto» (las de eventos con tema) o lista de archivos separados por comas (01.png,04.png).
    Idempotente: la clave en estado.json es stories_v2/<archivo>. No borra las antiguas (la API de Meta no permite borrar stories)."""
    import render
    carpeta = carpetas(fecha, "diario")
    estado = ag.cargar_estado(carpeta)
    man = ag.cargar_json(carpeta / "manifiesto.json") or ag.salir("No hay manifiesto: ejecuta render.py")
    if ag.modo() != "publicar":
        ag.salir("MODO no es «publicar»: no se republica nada.")
    datos = ag.cargar_eventos(carpeta)
    validos = ag.eventos_validos(datos.get("eventos", []), log=lambda m: None)
    render.resolver_imagenes(validos, carpeta)
    nuevos = carpeta / "stories_v2"
    with render.Renderer() as r:
        render.render_stories(r, validos, fecha, nuevos)
        if r.problemas:
            ag.salir("QA anti-recortes con problemas en las stories corregidas: " + "; ".join(f"{x['archivo']} {x['problemas'][:1]}" for x in r.problemas[:5]))
    tema = {e.get("id"): e.get("tema") for e in validos}
    if seleccion == "auto":
        archivos = [d["archivo"] for d in man.get("stories", []) if tema.get(d.get("id"))]
    else:
        archivos = [x.strip() for x in seleccion.split(",") if x.strip()]
    print(f"Se republican {len(archivos)} stories corregidas: {', '.join(archivos)}")
    ok, msg, _ = comprobar_token()
    if not ok:
        ag.salir(f"Token no válido: {msg}")
    cuota.esperar_para_publicar(30, log=print)
    uso, total = limite_publicaciones()
    if uso + len(archivos) > total:
        ag.salir(f"Límite de publicaciones de 24 h insuficiente ({uso}/{total}, se necesitan {len(archivos)})")
    subir_a_main(carpeta, fecha)
    urls = {a_: url_publica(nuevos / a_) for a_ in archivos}
    for a_, u in urls.items():
        esperar_200(u)
    fallos = []
    for a_ in archivos:
        clave = f"stories_v2/{a_}"
        ok_ig = intentar(estado, clave, "instagram", ig_story, urls[a_])
        ok_fb = intentar(estado, clave, "facebook", fb_story, urls[a_])
        ag.guardar_estado(carpeta, estado)
        if not (ok_ig and ok_fb):
            fallos.append(clave)
    ag.log_estado(estado, f"stories corregidas republicadas: {len(archivos) - len(fallos)}/{len(archivos)}")
    ag.guardar_estado(carpeta, estado)
    if fallos:
        print("Fallos:", ", ".join(fallos), file=sys.stderr)


def construir_plan(carpeta, tipo, man, eventos, fecha):
    """Lista de publicaciones: cada una con archivos, caption y funciones de IG/FB."""
    plan = []
    caption = (carpeta / "caption.txt").read_text(encoding="utf-8") if (carpeta / "caption.txt").exists() else ""
    if tipo in ("diario", "mensual"):  # «Planes del finde» solo sale como reel (tipo reel); no hay carrusel de finde
        if not caption:
            ag.salir(f"Falta {carpeta/'caption.txt'}")
        imgs = [carpeta / "carrusel" / d["archivo"] for d in man["carrusel"]]
        alts = [d["alt_text"] for d in man["carrusel"]]
        tags = [d.get("etiquetas") or [] for d in man["carrusel"]]
        import crecimiento
        cols = crecimiento.colaboradores(eventos)          # hasta 3 invitados como colaboradores (organizadores/artistas/lugares verificados)
        com = crecimiento.comentario_post(eventos, fecha) if tipo == "diario" else None  # primer comentario con pregunta y lista rápida
        plan.append({"clave": "carrusel", "archivos": imgs,
                     "ig": lambda urls, alts=alts, tags=tags, cols=cols, com=com: ig_carrusel(urls, alts, caption, tags, cols, com), "fb": lambda urls: fb_carrusel(urls, caption)})
    if tipo == "diario":
        for d in man.get("stories", []):
            plan.append({"clave": f"stories/{d['archivo']}", "archivos": [carpeta / "stories" / d["archivo"]],
                         "ig": lambda urls: ig_story(urls[0]), "fb": lambda urls: fb_story(urls[0])})
    if tipo == "noche":
        for d in man.get("noche", []):
            plan.append({"clave": f"noche/{d['archivo']}", "archivos": [carpeta / "noche" / d["archivo"]],
                         "ig": lambda urls: ig_story(urls[0]), "fb": lambda urls: fb_story(urls[0])})
    if tipo == "reel":
        v = carpeta / "reel" / "reel.mp4"
        import etiquetas as et
        tags = et.para_diapositiva(eventos)  # todos los perfiles de los eventos del reel (máx. 20)
        import crecimiento
        cols = crecimiento.colaboradores(eventos)
        cap = (carpeta / "caption.txt").read_text(encoding="utf-8") if (carpeta / "caption.txt").exists() else ag.salir("Falta caption.txt")
        plan.append({"clave": "reel", "archivos": [v, carpeta / "reel" / "portada.png"], "ig": lambda urls, tags=tags, cols=cols: ig_reel(urls[0], cap, urls[1], tags, cols), "fb": lambda urls: fb_reel(urls[0], cap)})
    return plan


def diagnostico():
    ok, msg, d = comprobar_token()
    print("Token:", "OK" if ok else "FALLO", "-", msg)
    if d.get("scopes"):
        print("Permisos:", ", ".join(d["scopes"]))
    for v in ("IG_USER_ID", "FB_PAGE_ID", "EMAIL_DESTINO"):
        print(f"{v}:", "definida" if ag.secreto(v) else "NO visible")
    print("MODO:", ag.modo(), "· PATROCINIOS:", "on" if ag.patrocinios_activos() else "off")
    if ok and ag.secreto("IG_USER_ID"):
        try:
            print("Límite 24 h (uso/total):", limite_publicaciones())
        except ErrorAPI as e:
            print("Límite: error", e)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", default=ag.hoy().isoformat())
    ap.add_argument("--tipo", choices=["diario", "noche", "finde", "reel", "mensual", "felicitacion"], default="diario")
    ap.add_argument("--esperar-hasta", metavar="HH:MM", help="espera a esa hora (Europe/Madrid) antes de llamar a la API, p. ej. 09:00")
    ap.add_argument("--diagnostico", action="store_true")
    ap.add_argument("--republicar-stories", metavar="auto|01.png,02.png", help="vuelve a publicar stories ya publicadas, corregidas (carpeta stories_v2)")
    ap.add_argument("--marcar-revision", action="store_true")
    ap.add_argument("--prueba", action="store_true", help="publica SOLO en Instagram, sin exigir revisión y sin guardar el estado (para pruebas que se borran a mano)")
    a = ap.parse_args()
    if a.prueba:
        PRUEBA = True
        ag.guardar_estado = lambda *x, **k: None
    if a.tipo == "finde":  # «Planes del finde» es solo reel: --tipo finde se trata como --tipo reel
        print("Aviso: «Planes del finde» solo se publica en formato reel; se usa --tipo reel.")
        a.tipo = "reel"
    if a.republicar_stories:
        republicar_stories(a.fecha, a.republicar_stories)
    elif a.diagnostico:
        diagnostico()
    elif a.marcar_revision:
        c = carpetas(a.fecha, a.tipo)
        e = ag.cargar_estado(c)
        if a.tipo in ("diario", "reel", "mensual"):  # la felicitación no lleva eventos ni fuentes web
            ok, faltan, total = cobertura_web(c, e)
            if not ok:
                notificar.enviar(f"Fuentes web sin leer ({a.tipo} {a.fecha})",
                                 f"El agente intentó publicar sin consultar {len(faltan)} de {total} fuentes web y búsquedas de descubrimiento:\n- "
                                 + "\n- ".join(faltan[:60]), clave=f"fuentes-sin-leer-{a.tipo}-{a.fecha}")
                ag.salir(f"No se puede marcar la revisión: faltan {len(faltan)} de {total} fuentes web por consultar (mínimo {int(MIN_COBERTURA_WEB*100)} %). "
                         "Consúltalas con WebFetch/WebSearch y anota CADA nombre en estado.json → fuentes_leidas (y en descubiertos_web las que dieron eventos):\n- "
                         + "\n- ".join(faltan))
            print(f"Fuentes web consultadas: {total - len(faltan)}/{total}")
        man = ag.cargar_json(c / "manifiesto.json", {}) or {}
        if man.get("qa_recortes"):
            ag.salir("No se puede marcar la revisión: el QA anti-recortes encontró textos cortados o pisados en las imágenes: "
                     + "; ".join(f"{x['archivo']} {x['problemas'][:1]}" for x in man["qa_recortes"][:6])
                     + ". Acorta nombres, lugares o descripciones en eventos.json, repite render.py y vuelve a marcar la revisión.")
        print("QA anti-recortes: limpio.")
        cap = c / "caption.txt"
        if cap.exists():
            mal = problemas_caption(cap.read_text(encoding="utf-8"))
            if mal:
                ag.salir("No se puede marcar la revisión: el caption supera los límites de Instagram: " + "; ".join(mal)
                         + ". Acórtalo (descripciones de cada línea más breves, menos @ por línea; nunca quites eventos) y vuelve a marcar la revisión.")
            print("Caption dentro de los límites de Instagram.")
        e["revision_final"] = {"hecha": True, "ts": ag.ahora().isoformat(timespec="seconds")}
        ag.guardar_estado(c, e)
        print("Revisión final registrada.")
    else:
        publicar(a.fecha, a.tipo, a.esperar_hasta)
