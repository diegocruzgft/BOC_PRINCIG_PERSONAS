// Pantalla del SANDBOX: grilla (10 por pagina, filtros por campo) + cargue Excel contra el runner local, para cualquiera de
// los parametros descritos por GET /sandbox/meta (misma fuente que el backend: clases de cada parametro). Si el parametro permite edicion
// manual (VIV_014) cada fila trae un boton Editar que llama PUT /api/update-param.
// Mismo origen que el runner (sin CORS). Se escribe con textContent (sin innerHTML) para no inyectar HTML.
let meta = [], cur = null, page = 1, totalPages = 1;
const $ = (id) => document.getElementById(id);

function qs() {
  const p = new URLSearchParams({ paramType: cur.paramType, page });
  for (const c of cur.columnas.filter((c) => c.filtro)) {
    const v = $("f_" + c.campo).value.trim();
    if (v) p.set(c.campo, v);
  }
  return p.toString();
}

function cell(tr, text, cls) { const td = document.createElement("td"); td.textContent = text; if (cls) td.className = cls; tr.appendChild(td); return td; }
function msg(text, cls) { $("estado").textContent = text; $("estado").className = cls || ""; }

function armarPantalla() {
  $("hu").textContent = cur.hu + (cur.editable.length ? " (cargue Excel y edicion manual de: " + cur.editable.join(", ") + ")" : " (cargue Excel, solo consulta)");
  const cab = $("cabecera"); cab.replaceChildren();
  for (const c of cur.columnas) { const th = document.createElement("th"); th.textContent = c.titulo; cab.appendChild(th); }
  if (cur.editable.length) { const th = document.createElement("th"); th.textContent = "Accion"; cab.appendChild(th); }
  const f = $("filtros"); f.replaceChildren();
  for (const c of cur.columnas.filter((c) => c.filtro)) {
    const i = document.createElement("input"); i.id = "f_" + c.campo; i.placeholder = c.titulo; f.appendChild(i);
  }
  $("errores").replaceChildren(); msg(""); page = 1; cargarGrilla();
}

async function editar(item, campo, td) {
  const nuevo = window.prompt("Nuevo valor de " + campo + " (0.125 o 12.5%)", item[campo]);
  if (nuevo === null) return;
  const clave = {}; for (const c of cur.columnas.filter((c) => c.llave)) clave[c.campo] = item[c.campo];
  const r = await fetch("/api/update-param?paramType=" + cur.paramType, { method: "PUT", headers: { "Content-Type": "application/json", "X-Usuario": $("usuario").value },
    body: JSON.stringify({ clave, cambios: { [campo]: nuevo } }) });
  const d = await r.json();
  if (r.ok) { msg("Registro actualizado.", "ok"); cargarGrilla(); } else { msg("Edicion rechazada: " + (d.error || d.errores.map((e) => e.mensaje).join("; ")), "err"); }
}

async function cargarGrilla() {
  const r = await fetch("/api/get-params?" + qs());
  const d = await r.json();
  if (!r.ok) { msg(d.error, "err"); return; }
  const u = d.ultimo_cargue;
  $("ultimoTxt").textContent = u ? `${u.usuario} - ${u.fecha_hora} (UTC)` : "sin cargues";
  const tb = $("filas"); tb.replaceChildren();
  for (const i of d.items) {
    const tr = document.createElement("tr");
    for (const c of cur.columnas) cell(tr, i[c.campo], c.tipo === "catalog" || c.tipo === "bool" ? "" : "n");
    if (cur.editable.length) {
      const td = document.createElement("td");
      for (const campo of cur.editable) { const b = document.createElement("button"); b.textContent = "Editar " + campo; b.onclick = () => editar(i, campo, td); td.appendChild(b); }
      tr.appendChild(td);
    }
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
  if (!f) { msg("Seleccione un archivo .xlsx", "err"); return; }
  const body = JSON.stringify({ fileName: f.name, contentBase64: toBase64(await f.arrayBuffer()) });
  const r = await fetch("/api/load-params?paramType=" + cur.paramType, { method: "POST", body, headers: { "Content-Type": "application/json", "X-Usuario": $("usuario").value } });
  const d = await r.json();
  if (r.ok) {
    msg(`Cargue exitoso: ${d.registros_cargados} registros (reemplazo de ${d.registros_reemplazados}).`, "ok");
    page = 1; await cargarGrilla();
  } else {
    msg("Cargue rechazado: no se modifico la informacion.", "err");
    for (const e of (d.errores || [{ mensaje: d.error }])) {
      const li = document.createElement("li"); li.textContent = (e.fila ? `Fila ${e.fila}: ` : "") + e.mensaje; $("errores").appendChild(li);
    }
  }
}

$("cargar").onclick = cargar;
$("buscar").onclick = () => { page = 1; cargarGrilla(); };
$("limpiar").onclick = () => { for (const c of cur.columnas.filter((c) => c.filtro)) $("f_" + c.campo).value = ""; page = 1; cargarGrilla(); };
$("ant").onclick = () => { if (page > 1) { page--; cargarGrilla(); } };
$("sig").onclick = () => { if (page < totalPages) { page++; cargarGrilla(); } };
$("reiniciar").onclick = async () => { await fetch("/sandbox/reset", { method: "POST" }); msg("Sandbox reiniciado."); page = 1; cargarGrilla(); };
$("param").onchange = () => { cur = meta.find((m) => m.paramType === $("param").value); armarPantalla(); };

(async () => {
  meta = await (await fetch("/sandbox/meta")).json();
  for (const m of meta) { const o = document.createElement("option"); o.value = m.paramType; o.textContent = `${m.hu} ${m.titulo}`; $("param").appendChild(o); }
  const want = new URLSearchParams(location.search).get("paramType");
  cur = meta.find((m) => m.paramType === want) || meta[0];
  $("param").value = cur.paramType;
  armarPantalla();
})();
