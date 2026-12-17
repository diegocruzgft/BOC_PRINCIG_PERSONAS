// Pantalla del SANDBOX Ola 4. Una seccion por HU (SECTIONS). Mismo origen que el runner; sin innerHTML (textContent).
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); kids.forEach((k) => e.append(k)); return e; };

function toBase64(buf) {
  let s = ""; const b = new Uint8Array(buf);
  for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
  return btoa(s);
}

// Seccion de cargue Excel + grilla de solo consulta (TO_114, TO_116)
function gridSection(cfg) {
  let page = 1, totalPages = 1;
  const filtros = cfg.filters.map(([k, label]) => el("input", { placeholder: label, id: `${cfg.type}_f_${k}` }));
  const file = el("input", { type: "file", accept: ".xlsx" });
  const user = el("input", { value: "usuario.ficticio", size: 16 });
  const estado = el("p"), errores = el("ul"), ultimo = el("span", { textContent: "-" });
  const head = el("tr"); cfg.columns.forEach(([, l]) => head.append(el("th", { textContent: l })));
  const body = el("tbody"), pag = el("span");
  async function grid() {
    const p = new URLSearchParams({ paramType: cfg.type, page });
    cfg.filters.forEach(([k], i) => { if (filtros[i].value.trim()) p.set(k, filtros[i].value.trim()); });
    const r = await fetch("/api/get-params?" + p), d = await r.json();
    if (!r.ok) { estado.textContent = d.error; estado.className = "err"; return; }
    ultimo.textContent = d.ultimo_cargue ? `${d.ultimo_cargue.usuario} - ${d.ultimo_cargue.fecha_hora} (UTC)` : "sin cargues";
    body.replaceChildren();
    d.items.forEach((i) => { const tr = el("tr"); cfg.columns.forEach(([k]) => tr.append(el("td", { textContent: i[k] ?? "" }))); body.append(tr); });
    totalPages = d.total_pages; pag.textContent = `Pagina ${d.page} de ${d.total_pages} (${d.total} registros)`;
  }
  async function cargar() {
    errores.replaceChildren();
    const f = file.files[0];
    if (!f) { estado.textContent = "Seleccione un archivo .xlsx"; estado.className = "err"; return; }
    const r = await fetch("/api/load-params?paramType=" + cfg.type, { method: "POST", headers: { "Content-Type": "application/json", "X-Usuario": user.value },
      body: JSON.stringify({ fileName: f.name, contentBase64: toBase64(await f.arrayBuffer()) }) });
    const d = await r.json();
    if (r.ok) { estado.textContent = `Cargue exitoso: ${d.registros_cargados} registros (se eliminaron ${d.registros_reemplazados} anteriores).`; estado.className = "ok"; page = 1; grid(); }
    else {
      estado.textContent = "Cargue rechazado: no se modifico la informacion."; estado.className = "err";
      (d.errores || [{ mensaje: d.error }]).forEach((e) => errores.append(el("li", { textContent: (e.fila ? `Fila ${e.fila}: ` : "") + e.mensaje + (e.filas ? ` (filas ${e.filas.join(", ")})` : "") })));
    }
  }
  filtros.forEach((i) => i.addEventListener("input", () => { page = 1; grid(); })); // filtro mientras se escribe
  const sec = el("section", {}, el("h2", { textContent: cfg.title }), el("p", { textContent: cfg.note }),
    el("p", {}, el("b", { textContent: "Ultimo cargue: " }), ultimo),
    el("fieldset", {}, el("legend", { textContent: "Cargue Excel (.xlsx)" }), file, "Usuario: ", user, el("button", { textContent: "Cargar", onclick: cargar }), estado, errores),
    el("div", {}, ...filtros), el("table", {}, el("thead", {}, head), body),
    el("p", {}, el("button", { textContent: "Anterior", onclick: () => { if (page > 1) { page--; grid(); } } }),
      el("button", { textContent: "Siguiente", onclick: () => { if (page < totalPages) { page++; grid(); } } }), pag));
  return { node: sec, refresh: grid };
}

// TO_117: descarga del historico (rango de fechas obligatorio). El rol sandbox viaja en X-Rol; el real lo toma del token.
function historySection() {
  const tipos = [["penalty_cred_acc", "Castigo abono a cuenta"], ["usury_rate", "Tasa de usura"], ["currentDeposists_percentageAv", "Porcentaje disponibilidad depósitos actuales"],
    ["pi_max_value", "Valor PI máxima"], ["min_rate_padlock", "Spread tasa mínima modelo"]];
  const sel = el("select", {}, ...tipos.map(([v, l]) => el("option", { value: v, textContent: l })));
  const ini = el("input", { type: "date" }), fin = el("input", { type: "date" });
  const rol = el("input", { value: "Administrador Pricing Personas", size: 30 });
  const msg = el("p");
  async function descargar() {
    const p = new URLSearchParams({ paramType: sel.value, fechaInicio: ini.value, fechaFin: fin.value });
    const r = await fetch("/api/download-history?" + p, { headers: { "X-Rol": rol.value } });
    if ((r.headers.get("Content-Type") || "").includes("spreadsheetml")) {
      const a = el("a", { href: URL.createObjectURL(await r.blob()), download: (r.headers.get("Content-Disposition") || "").split('filename="')[1]?.replace('"', "") || "historico.xlsx" });
      document.body.append(a); a.click(); a.remove();
      msg.textContent = "Descarga generada."; msg.className = "ok";
    } else {
      const d = await r.json();
      msg.textContent = d.error || d.mensaje; msg.className = r.ok ? "" : "err";
    }
  }
  const node = el("section", {}, el("h2", { textContent: "TO_117 Descarga del histórico (parámetros de valor único)" }),
    el("p", { textContent: "Rango de fechas obligatorio (inclusivo, hora de Colombia, máximo 12 meses). Solo el rol Administrador Pricing Personas." }),
    el("div", {}, sel, " Desde ", ini, " Hasta ", fin, " Rol (sandbox): ", rol, el("button", { textContent: "Descargar Excel", onclick: descargar })), msg);
  return { node };
}

const SECTIONS = [
  gridSection({
    type: "special_segments", title: "TO_114 Tasas segmentos especiales",
    note: "Cada cargue exitoso elimina todos los registros anteriores. Grilla de solo consulta, 10 por pagina; orden y filtro por los 5 campos.",
    columns: [["segmento_especial", "Segmento especial"], ["segmento", "Segmento"], ["destino", "Destino"], ["seguro_cuota_protegida", "Seguro cuota protegida"],
      ["seguro_vive_la_vida", "Seguro vive la vida"], ["tasa_especial_mv", "Tasa especial MV"], ["fecha_vigencia", "Fecha vigencia"], ["estado", "Estado"]],
    filters: [["segmento_especial", "Segmento especial"], ["segmento", "Segmento"], ["destino", "Destino"], ["seguro_cuota_protegida", "Seguro cuota protegida"], ["seguro_vive_la_vida", "Seguro vive la vida"]],
  }),
  gridSection({
    type: "commercial_plant", title: "TO_116 Planta comercial",
    note: "Un codigo repetido en el archivo (sin distinguir mayusculas ni espacios) rechaza el cargue completo. Grilla ordenada por Zona comercial.",
    columns: [["codigo", "Código del comercial"], ["usuario_comercial_originador", "Usuario comercial originador"], ["zona_comercial", "Zona comercial"]],
    filters: [],
  }),
  historySection(),
];
SECTIONS.forEach((s) => { $("secciones").append(s.node); s.refresh && s.refresh(); });
$("reiniciar").onclick = async () => { await fetch("/sandbox/reset", { method: "POST" }); location.reload(); };
