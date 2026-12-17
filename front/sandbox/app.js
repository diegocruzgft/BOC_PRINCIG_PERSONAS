// Pantalla del SANDBOX: grilla con paginacion, orden y filtro del lado del servidor (MPP_002) + cargue Excel (VIV_018).
// Mismo origen que el runner (sin CORS). Se escribe con textContent (sin innerHTML) para no inyectar HTML.
// Constantes de los supuestos S002-1/S002-2 (en el modulo real viven en la configuracion de la grilla).
const DEBOUNCE_MS = 300, MIN_CHARS = 2, DEFAULT_SIZE = 10;
const PT = "paramType=opex_vivienda";
let page = 1, totalPages = 1, sort = "segmento", dir = "asc", timer = null;
const $ = (id) => document.getElementById(id);
const FILTROS = [["segmento", "f_segmento"], ["linea", "f_linea"], ["rango_plazo_inferior", "f_plazo"], ["rango_monto_inferior", "f_monto"]];

// S002-2: un texto de 1 caracter no consulta (se manda sin ese filtro); vacio o >= MIN_CHARS si.
function filtroVale(id, v) { return v !== "" && (id === "f_plazo" || id === "f_monto" ? true : v.length >= MIN_CHARS); }

function qs() {
  const p = new URLSearchParams({ paramType: "opex_vivienda", page, size: $("size").value, sort, dir });
  for (const [k, id] of FILTROS) { const v = $(id).value.trim(); if (filtroVale(id, v)) p.set(k, v); }
  return p.toString();
}

function cell(tr, text, cls) { const td = document.createElement("td"); td.textContent = text; if (cls) td.className = cls; tr.appendChild(td); }

function dibujarPaginas() {
  const box = $("pager"); box.replaceChildren();
  const add = (label, n, cur) => { const b = document.createElement("button"); b.textContent = label; if (cur) b.className = "cur"; b.onclick = () => { page = n; cargarGrilla(); }; box.appendChild(b); };
  if (page > 1) add("Anterior", page - 1);
  for (let n = 1; n <= totalPages; n++) add(String(n), n, n === page);  // las n paginas al pie de la grilla
  if (page < totalPages) add("Siguiente", page + 1);
}

function marcarOrden() {
  for (const th of document.querySelectorAll("th[data-sort]")) {
    const base = th.textContent.replace(/ [▲▼]$/, "");
    th.textContent = th.dataset.sort === sort ? base + (dir === "asc" ? " ▲" : " ▼") : base;
  }
}

async function cargarGrilla() {
  const r = await fetch("/api/get-params?" + qs());
  const d = await r.json();
  if (!r.ok) { $("estado").textContent = d.error; $("estado").className = "err"; return; }
  const u = d.ultimo_cargue;
  $("ultimoTxt").textContent = u ? `${u.usuario} - ${u.fecha_hora} (UTC)` : "sin cargues";
  const tb = $("filas"); tb.replaceChildren();
  for (const i of d.items) {
    const tr = document.createElement("tr");
    cell(tr, i.segmento); cell(tr, i.linea); cell(tr, i.rango_plazo_inferior, "n"); cell(tr, i.rango_monto_inferior, "n"); cell(tr, i.opex_ea, "n");
    tb.appendChild(tr);
  }
  totalPages = d.total_pages;
  $("pag").textContent = `Página ${d.page} de ${d.total_pages} (${d.total} registros)`;
  marcarOrden(); dibujarPaginas();
}

// Al cambiar filtro (tras DEBOUNCE_MS) o tamaño de página se vuelve a la página 1.
function programarBusqueda() { clearTimeout(timer); timer = setTimeout(() => { page = 1; cargarGrilla(); }, DEBOUNCE_MS); }

function toBase64(buf) {
  let s = ""; const b = new Uint8Array(buf);
  for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
  return btoa(s);
}

async function cargar() {
  const f = $("archivo").files[0];
  $("errores").replaceChildren();
  if (!f) { $("estado").textContent = "Seleccione un archivo .xlsx"; $("estado").className = "err"; return; }
  const body = JSON.stringify({ fileName: f.name, contentBase64: toBase64(await f.arrayBuffer()) });
  const r = await fetch("/api/load-params?" + PT, { method: "POST", body, headers: { "Content-Type": "application/json", "X-Usuario": $("usuario").value } });
  const d = await r.json();
  if (r.ok) {
    $("estado").textContent = `Cargue exitoso: ${d.registros_cargados} registros (reemplazo de ${d.registros_reemplazados}).`; $("estado").className = "ok";
    page = 1; await cargarGrilla();
  } else {
    $("estado").textContent = "Cargue rechazado: no se modifico la informacion."; $("estado").className = "err";
    for (const e of (d.errores || [{ mensaje: d.error }])) {
      const li = document.createElement("li"); li.textContent = (e.fila ? `Fila ${e.fila}: ` : "") + e.mensaje; $("errores").appendChild(li);
    }
  }
}

$("size").value = String(DEFAULT_SIZE);
$("size").onchange = () => { page = 1; cargarGrilla(); };
for (const [, id] of FILTROS) $(id).oninput = programarBusqueda;
for (const th of document.querySelectorAll("th[data-sort]")) th.onclick = () => {
  if (sort === th.dataset.sort) dir = dir === "asc" ? "desc" : "asc"; else { sort = th.dataset.sort; dir = "asc"; }
  page = 1; cargarGrilla();
};
$("cargar").onclick = cargar;
$("limpiar").onclick = () => { for (const [, id] of FILTROS) $(id).value = ""; page = 1; cargarGrilla(); };
$("reiniciar").onclick = async () => { await fetch("/sandbox/reset", { method: "POST" }); $("estado").textContent = "Sandbox reiniciado."; page = 1; cargarGrilla(); };
cargarGrilla();

// ---- TO_113: vista del ultimo cargue del valor unico (sin orden ni paginacion) ----
const DEP = "paramType=currentDeposists_percentageAv";
async function cargarDepositos() {
  const d = await (await fetch("/api/get-params?" + DEP)).json();
  const tb = $("dep_filas"); tb.replaceChildren();
  if (d.ultimo_cargue) {
    const tr = document.createElement("tr");
    cell(tr, d.ultimo_cargue.fecha_hora); cell(tr, d.ultimo_cargue.usuario); cell(tr, d.ultimo_cargue.valor, "n");
    tb.appendChild(tr);
    $("dep_msg").textContent = "";
  } else {
    $("dep_msg").textContent = d.mensaje;  // sin cargues: mensaje configurado, sin valor inventado
  }
}
$("dep_guardar").onclick = async () => {
  const r = await fetch("/api/save-param?" + DEP, { method: "POST", headers: { "Content-Type": "application/json", "X-Usuario": $("dep_usuario").value }, body: JSON.stringify({ valor: $("dep_valor").value }) });
  const d = await r.json();
  $("dep_estado").textContent = r.ok ? "Valor guardado." : (d.errores ? d.errores[0].mensaje : d.error);
  $("dep_estado").className = r.ok ? "ok" : "err";
  if (r.ok) cargarDepositos();
};

// ---- TO_115: Segmento especial (sin Id, orden por Descripcion, filtro al escribir) ----
let segPage = 1, segPages = 1, segDir = "asc", segTimer = null;
async function cargarSegmentos() {
  const p = new URLSearchParams({ paramType: "special_segments_admin", page: segPage, size: $("seg_size").value, sort: "descripcion", dir: segDir });
  const f = $("seg_f").value.trim();
  if (f.length >= MIN_CHARS) p.set("descripcion", f);   // S002-2: un solo caracter no consulta
  const d = await (await fetch("/api/get-params?" + p)).json();
  const tb = $("seg_filas"); tb.replaceChildren();
  // d.hidden_fields = ["id"]: el Id viaja en la respuesta pero NO se dibuja (criterio 1)
  for (const i of d.items) { const tr = document.createElement("tr"); cell(tr, i.descripcion); tb.appendChild(tr); }
  segPages = d.total_pages;
  $("seg_pag").textContent = `Página ${d.page} de ${d.total_pages} (${d.total} registros)`;
  const box = $("seg_pager"); box.replaceChildren();
  for (let n = 1; n <= segPages; n++) { const b = document.createElement("button"); b.textContent = String(n); if (n === d.page) b.className = "cur"; b.onclick = () => { segPage = n; cargarSegmentos(); }; box.appendChild(b); }
  document.querySelector("th[data-segsort]").textContent = "Descripción" + (segDir === "asc" ? " ▲" : " ▼");
}
$("seg_size").value = String(DEFAULT_SIZE);
$("seg_size").onchange = () => { segPage = 1; cargarSegmentos(); };
$("seg_f").oninput = () => { clearTimeout(segTimer); segTimer = setTimeout(() => { segPage = 1; cargarSegmentos(); }, DEBOUNCE_MS); };
document.querySelector("th[data-segsort]").onclick = () => { segDir = segDir === "asc" ? "desc" : "asc"; segPage = 1; cargarSegmentos(); };

// ---- pestanas ----
const TABS = { s_opex: cargarGrilla, s_dep: cargarDepositos, s_seg: cargarSegmentos };
for (const b of document.querySelectorAll("#nav button")) b.onclick = () => {
  for (const id of Object.keys(TABS)) $(id).hidden = id !== b.dataset.tab;
  TABS[b.dataset.tab]();
};
