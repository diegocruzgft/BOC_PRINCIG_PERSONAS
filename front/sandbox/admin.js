// Pantalla del SANDBOX para tablas administrables (TO_100, VIV_023): grilla 10/pagina, busqueda mientras se escribe,
// crear, editar y (si la tabla lo permite) eliminar. Mismo origen que el runner. textContent (sin innerHTML).
const TABLES = {
  estamentos: { title: "Estamentos (TO_100)", deletable: true, estado: false, columns: ["id", "descripcion"], labels: ["ID_ESTAMENTOS", "DESCRIPCION"] },
};
TABLES.seguros_vivienda = { title: "Seguros Vivienda (VIV_023)", deletable: false, estado: true,
  columns: ["id", "descripcion", "estado", "usuario_actualizacion", "fecha_actualizacion"],
  labels: ["Id seguro", "Descripción", "Estado", "Usuario última actualización", "Fecha y hora (UTC)"] };  // sin borrado: se inactiva con Estado
const KEY = new URLSearchParams(location.search).get("table") || "estamentos";
const T = TABLES[KEY] || TABLES.estamentos;
let page = 1, totalPages = 1, editingId = null;
const $ = (id) => document.getElementById(id);
const say = (msg, cls) => { $("estado").textContent = msg; $("estado").className = cls || ""; };

function qs() {
  const p = new URLSearchParams({ table: KEY, page });
  if ($("busqueda").value.trim()) p.set("descripcion", $("busqueda").value.trim());
  if (T.estado && $("f_estado").value) p.set("estado", $("f_estado").value);
  return p.toString();
}
const call = async (method, route, query, body) => {
  const r = await fetch(`/api/admin/${route}?` + query, { method, headers: { "Content-Type": "application/json", "X-Usuario": $("usuario").value },
    body: body ? JSON.stringify(body) : undefined });
  return { ok: r.ok, status: r.status, data: await r.json() };
};
function cell(tr, text, cls) { const td = document.createElement("td"); td.textContent = text ?? ""; if (cls) td.className = cls; tr.appendChild(td); return td; }
function button(td, text, fn) { const b = document.createElement("button"); b.textContent = text; b.onclick = fn; td.appendChild(b); }

async function cargarGrilla() {
  const { ok, data } = await call("GET", "get-table", qs());
  if (!ok) return say(data.error, "err");
  const tb = $("filas"); tb.replaceChildren();
  for (const i of data.items) {
    const tr = document.createElement("tr");
    for (const c of T.columns) cell(tr, i[c], c === "id" ? "n" : "");
    const acc = cell(tr, "");
    button(acc, "Editar", () => editar(i));
    if (T.deletable) button(acc, "Eliminar", () => eliminar(i));
    tb.appendChild(tr);
  }
  totalPages = data.total_pages;
  $("pag").textContent = `Pagina ${data.page} de ${data.total_pages} (${data.total} registros)`;
}
function editar(i) {
  editingId = i.id; $("c_id").value = i.id; $("c_desc").value = i.descripcion;
  if (T.estado) $("c_estado").value = i.estado;
  $("leyenda").textContent = "Editar registro " + i.id; say("");
}
function nuevo() { editingId = null; $("c_id").value = ""; $("c_desc").value = ""; if (T.estado) $("c_estado").value = "Activo"; $("leyenda").textContent = "Nuevo registro"; }
async function guardar() {
  const body = { descripcion: $("c_desc").value };
  if (T.estado) body.estado = $("c_estado").value;
  const r = editingId ? await call("PUT", "save-record", `table=${KEY}&id=${editingId}`, body) : await call("POST", "save-record", `table=${KEY}`, body);
  if (!r.ok) return say(r.data.error, "err");   // duplicado, descripcion vacia, etc. (mensajes del backend)
  say(editingId ? "Registro actualizado." : "Registro creado con ID " + r.data.id + ".", "ok");
  nuevo(); await cargarGrilla();
}
async function eliminar(i) {
  const r = await call("DELETE", "delete-record", `table=${KEY}&id=${i.id}`);
  if (!r.ok) return say(r.data.error, "err");    // p. ej. "No se puede eliminar: el estamento esta en uso"
  say("Registro eliminado.", "ok"); await cargarGrilla();
}
async function auditoria() {
  const { data } = await call("GET", "get-audit", `table=${KEY}`);
  const ul = $("auditoria"); ul.replaceChildren();
  for (const a of data.items) {
    const li = document.createElement("li");
    li.textContent = `${a.fecha_hora} ${a.usuario} ${a.operacion} #${a.id_registro} antes=${a.valor_anterior ?? "-"} despues=${a.valor_nuevo ?? "-"}`;
    ul.appendChild(li);
  }
}

$("titulo").textContent = T.title;
const heads = T.labels.concat(["Acciones"]);
for (const h of heads) { const th = document.createElement("th"); th.textContent = h; $("cabecera").appendChild(th); }
$("f_estado").hidden = !T.estado; $("l_estado").hidden = !T.estado;
$("busqueda").oninput = () => { page = 1; cargarGrilla(); };   // filtra mientras se escribe
$("f_estado").onchange = () => { page = 1; cargarGrilla(); };
$("guardar").onclick = guardar; $("nuevo").onclick = nuevo; $("verAuditoria").onclick = auditoria;
$("ant").onclick = () => { if (page > 1) { page--; cargarGrilla(); } };
$("sig").onclick = () => { if (page < totalPages) { page++; cargarGrilla(); } };
$("reiniciar").onclick = async () => { await fetch("/sandbox/reset", { method: "POST" }); say("Sandbox reiniciado."); page = 1; nuevo(); cargarGrilla(); };
cargarGrilla();
