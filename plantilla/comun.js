// Utilidades compartidas por las plantillas.
function esc(s) { return String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
function foto(ev) { return (ev.imagen && ev.imagen.ruta_abs) ? `url('${ev.imagen.ruta_abs}')` : "none"; }
function horaTxt(ev) {
  if (ev.horario_dia) return ev.horario_dia;  // horario de ese día tal cual (p. ej. «10:00–14:00 y 16:00–19:00»)
  if (ev.todo_el_dia || (!ev.hora_inicio && ev.etiqueta)) return "Todo el día";
  if (!ev.hora_inicio) return "Consultar horario";
  return ev.hora_fin ? `${ev.hora_inicio}–${ev.hora_fin}` : ev.hora_inicio;
}
function precioTxt(ev) { return ev.precio || "Consultar"; }
function fechaCorta(f) {
  const m = ["ene","feb","mar","abr","may","jun","jul","ago","sep","oct","nov","dic"];
  const d = new Date(f + "T12:00:00"); return `${d.getDate()} ${m[d.getMonth()]}`;
}
async function listo() {
  await document.fonts.ready; // espera a que carguen las imágenes de fondo
  const urls = [...document.querySelectorAll("[style*='url(']")].map(e => (e.style.backgroundImage.match(/url\(["']?(.*?)["']?\)/) || [])[1]).filter(Boolean);
  await Promise.all(urls.map(u => new Promise(r => { const i = new Image(); i.onload = i.onerror = r; i.src = u; })));
  ajustarTextos();
}

// ---- Ajuste automático: NADA se corta. Primero se reduce el texto (zoom) hasta que quepa; solo como último recurso se recorta con «…» ----
function _desborda(el) { return el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1; }
function _clamp(el, on) { el.style.webkitLineClamp = on ? "" : "unset"; el.style.display = on ? "" : "block"; el.style.overflow = on ? "" : "visible"; el.style.flexShrink = on ? "" : "0"; }
function ajustarTextos() {
  // Diapositivas de eventos: cada tarjeta ajusta su bloque de texto
  document.querySelectorAll(".ev .txt").forEach(t => {
    const cl = [...t.querySelectorAll(".clamp1,.clamp2,.clamp3")];
    cl.forEach(e => _clamp(e, false));
    let z = 1; const hijos = [...t.children]; hijos.forEach(h => h.style.flexShrink = "0");
    while (_desborda(t) && z > 0.5) { z = +(z - 0.03).toFixed(2); hijos.forEach(h => h.style.zoom = z); }
    if (_desborda(t)) { cl.forEach(e => _clamp(e, true)); }   // último recurso: «…»
    t.dataset.zoom = z;
  });
  // Stories: la zona segura (250 px arriba y abajo) debe contener todo
  const zona = document.querySelector(".story .zona");
  if (zona) {
    const foto = zona.querySelector(".foto"), bloques = [...zona.children].filter(e => e !== foto && !e.classList.contains("fila") || e.classList.contains("fila") && e !== zona.firstElementChild);
    const cl = [...zona.querySelectorAll(".clamp1,.clamp2,.clamp3")];
    cl.forEach(e => _clamp(e, false));
    const exceso = () => zona.scrollHeight - zona.clientHeight;
    let mh = parseFloat(getComputedStyle(foto).minHeight) || 440;
    while (exceso() > 1 && mh > 260) { mh = Math.max(260, mh - Math.max(8, exceso())); foto.style.minHeight = mh + "px"; foto.style.flexBasis = "0"; }
    let z = 1;
    while (exceso() > 1 && z > 0.6) { z = +(z - 0.03).toFixed(2); bloques.forEach(e => e.style.zoom = z); }
    if (exceso() > 1) cl.forEach(e => _clamp(e, true));
    zona.dataset.zoom = z;
  }
}

// ---- Identidad modular ----
function aplicarTema(d) {
  document.body.dataset.tema = d.tema || "base";
  if (d.tinte !== undefined && d.tinte !== null) document.body.dataset.tinte = d.tinte;  // color del día en diapositivas, cierre y stories
}
function logo(d, cls = "", tam = 100) {
  const pre = d.prefijo || "Planes en", ciudad = d.ciudad || "Cádiz";
  return `<div class="logo ${cls}" style="font-size:${tam}px"><span class="pre">${esc(pre)}</span><span class="ciudad">${esc(ciudad)}</span></div>`;
}
function ajustar(maxAncho) { // reduce el tamaño de la ciudad hasta que quepa (nombres largos)
  document.querySelectorAll(".logo:not(.mini)").forEach(l => {
    let s = parseFloat(l.style.fontSize), c = l.querySelector(".ciudad");
    while (c.scrollWidth > (l.dataset.max || maxAncho) && s > 24) { s -= 2; l.style.fontSize = s + "px"; }
  });
}

// Foto de evento: cover por defecto; "contain" (con fondo desenfocado) para carteles verticales o imágenes pequeñas
function fotoAttrs(ev) {
  const u = foto(ev), im = ev.imagen || {};
  const aj = im.ajuste === "contain" ? "contain" : "cover";
  return `style="--img:${u};background-image:${u}" data-aj="${aj}"`;
}
