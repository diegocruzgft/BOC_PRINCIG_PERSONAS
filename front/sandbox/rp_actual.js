// Pantalla del SANDBOX de RP Actual Vivienda: grilla de solo consulta (10 por pagina, 4 filtros) + cargue Excel.
// Mismo origen que el runner. Se escribe con textContent (sin innerHTML).
let page = 1, totalPages = 1;
const $ = (id) => document.getElementById(id);
const COLS = ["segmento", "linea", "rango_inferior", "cluster", "rango_cluster", "piso", "techo", "pond_actual", "pond_nuevo"];
const NUM = new Set(["rango_inferior", "piso", "techo", "pond_actual", "pond_nuevo"]);

function qs() {
  const p = new URLSearchParams({ paramType: "rp_actual_vivienda", page });
  for (const f of ["segmento", "linea", "cluster", "rango_cluster"]) if ($("f_" + f).value.trim()) p.set(f, $("f_" + f).value.trim());
  return p.toString();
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
    for (const c of COLS) { const td = document.createElement("td"); td.textContent = i[c]; if (NUM.has(c)) td.className = "n"; tr.appendChild(td); }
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
  const r = await fetch("/api/load-params?paramType=rp_actual_vivienda", { method: "POST", body, headers: { "Content-Type": "application/json", "X-Usuario": $("usuario").value } });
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

$("cargar").onclick = cargar;
$("buscar").onclick = () => { page = 1; cargarGrilla(); };
$("limpiar").onclick = () => { for (const f of ["segmento", "linea", "cluster", "rango_cluster"]) $("f_" + f).value = ""; page = 1; cargarGrilla(); };
$("ant").onclick = () => { if (page > 1) { page--; cargarGrilla(); } };
$("sig").onclick = () => { if (page < totalPages) { page++; cargarGrilla(); } };
$("reiniciar").onclick = async () => { await fetch("/sandbox/reset", { method: "POST" }); $("estado").textContent = "Sandbox reiniciado."; page = 1; cargarGrilla(); };
cargarGrilla();
