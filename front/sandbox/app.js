// Pantalla del SANDBOX: grilla de solo consulta (10 por pagina, 4 filtros) + cargue Excel contra el runner local.
// Mismo origen que el runner (sin CORS). Se escribe con textContent (sin innerHTML) para no inyectar HTML.
const PT = "paramType=opex_vivienda";
let page = 1, totalPages = 1;
const $ = (id) => document.getElementById(id);

function qs() {
  const p = new URLSearchParams({ paramType: "opex_vivienda", page });
  for (const [k, id] of [["segmento", "f_segmento"], ["linea", "f_linea"], ["rango_plazo_inferior", "f_plazo"], ["rango_monto_inferior", "f_monto"]])
    if ($(id).value.trim()) p.set(k, $(id).value.trim());
  return p.toString();
}

function cell(tr, text, cls) { const td = document.createElement("td"); td.textContent = text; if (cls) td.className = cls; tr.appendChild(td); }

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
  $("pag").textContent = `Pagina ${d.page} de ${d.total_pages} (${d.total} registros)`;
}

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
    $("estado").textContent = `Cargue exitoso: ${d.registros_cargados} registros${d.registros_reemplazados === undefined ? "" : ` (reemplazo de ${d.registros_reemplazados})`}.`; $("estado").className = "ok";
    page = 1; await cargarGrilla();
  } else {
    $("estado").textContent = "Cargue rechazado: no se modifico la informacion."; $("estado").className = "err";
    for (const e of (d.errores || [{ mensaje: d.error }])) {
      const li = document.createElement("li"); li.textContent = (e.fila ? `Fila ${e.fila}: ` : "") + e.mensaje; $("errores").appendChild(li);
    }
  }
}

$("cargar").onclick = cargar;
$("buscar").onclick = () => { page = 1; cargarGrilla(); };
$("limpiar").onclick = () => { for (const id of ["f_segmento", "f_linea", "f_plazo", "f_monto"]) $(id).value = ""; page = 1; cargarGrilla(); };
$("ant").onclick = () => { if (page > 1) { page--; cargarGrilla(); } };
$("sig").onclick = () => { if (page < totalPages) { page++; cargarGrilla(); } };
$("reiniciar").onclick = async () => { await fetch("/sandbox/reset", { method: "POST" }); $("estado").textContent = "Sandbox reiniciado."; page = 1; cargarGrilla(); };
cargarGrilla();
