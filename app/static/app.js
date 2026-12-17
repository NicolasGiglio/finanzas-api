/**
 * Finanzas — frontend SPA en JavaScript puro (ES modules, fetch, <dialog>, SVG).
 */

// ------------------------------------------------------------------ API client
const api = {
    async request(url, opciones = {}) {
        const resp = await fetch(url, {
            headers: { 'Content-Type': 'application/json' },
            ...opciones,
        });
        if (resp.status === 204) return null;
        const datos = await resp.json();
        if (!resp.ok) {
            const error = new Error(datos.error || 'Error inesperado');
            error.detalles = datos.detalles;
            throw error;
        }
        return datos;
    },
    categorias: () => api.request('/api/categorias'),
    transacciones: (params) => api.request(`/api/transacciones?${new URLSearchParams(params)}`),
    resumen: (mes) => api.request(`/api/resumen?mes=${mes}`),
    crear: (datos) => api.request('/api/transacciones', { method: 'POST', body: JSON.stringify(datos) }),
    actualizar: (id, datos) => api.request(`/api/transacciones/${id}`, { method: 'PUT', body: JSON.stringify(datos) }),
    eliminar: (id) => api.request(`/api/transacciones/${id}`, { method: 'DELETE' }),
};

// ------------------------------------------------------------------ utilidades
const $ = (sel) => document.querySelector(sel);
const moneda = new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS' });
const monedaCorta = new Intl.NumberFormat('es-AR', { notation: 'compact', maximumFractionDigits: 1 });
const nombreMes = (ym) => new Date(`${ym}-15`).toLocaleDateString('es-AR', { month: 'short' });

/** Fecha local en formato YYYY-MM-DD (toISOString usa UTC y puede cambiar el día). */
const hoyISO = () => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

const escapar = (texto) => String(texto).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
));

function debounce(fn, ms = 300) {
    let t;
    return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

function toast(mensaje, tipo = 'ok') {
    const el = $('#toast');
    el.textContent = mensaje;
    el.className = `toast visible ${tipo}`;
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove('visible'), 2500);
}

function sumarMeses(ym, n) {
    const [a, m] = ym.split('-').map(Number);
    const d = new Date(a, m - 1 + n, 1);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
}

// ------------------------------------------------------------------ estado
const estado = {
    mes: hoyISO().slice(0, 7),
    categorias: [],
    transacciones: [],
    editandoId: null,
};

// ------------------------------------------------------------------ render
function renderResumen(r) {
    $('#statIngresos').textContent = moneda.format(r.ingresos);
    $('#statGastos').textContent = moneda.format(r.gastos);
    const balance = $('#statBalance');
    balance.textContent = moneda.format(r.balance);
    balance.className = r.balance >= 0 ? 'pos' : 'neg';
    $('#statAhorro').textContent = r.tasa_ahorro === null ? '—' : `${r.tasa_ahorro}%`;

    // Barras horizontales por categoría
    const max = Math.max(...r.por_categoria.map((c) => c.total), 1);
    $('#listaCategorias').innerHTML = r.por_categoria.length
        ? r.por_categoria.map((c) => `
            <li>
                <div class="barra-label"><span>${escapar(c.categoria)}</span><strong>${moneda.format(c.total)}</strong></div>
                <div class="barra"><div style="width:${(c.total / max) * 100}%;background:${c.color}"></div></div>
            </li>`).join('')
        : '<li class="vacio">Sin gastos este mes.</li>';

    renderEvolucion(r.evolucion);
}

/** Gráfico de barras agrupadas en SVG, generado a mano. */
function renderEvolucion(datos) {
    const W = 520, H = 220, pad = { t: 10, r: 10, b: 28, l: 48 };
    const max = Math.max(...datos.flatMap((d) => [d.ingresos, d.gastos]), 1);
    const ancho = (W - pad.l - pad.r) / Math.max(datos.length, 1);
    const barra = Math.min(22, ancho / 3);
    const y = (v) => H - pad.b - (v / max) * (H - pad.t - pad.b);

    const lineas = [0, 0.25, 0.5, 0.75, 1].map((p) => {
        const v = max * p;
        return `<line x1="${pad.l}" x2="${W - pad.r}" y1="${y(v)}" y2="${y(v)}" class="grid-line"/>
                <text x="${pad.l - 6}" y="${y(v) + 4}" text-anchor="end">${monedaCorta.format(v)}</text>`;
    }).join('');

    const barras = datos.map((d, i) => {
        const x = pad.l + i * ancho + ancho / 2;
        return `
            <rect x="${x - barra - 2}" y="${y(d.ingresos)}" width="${barra}" height="${H - pad.b - y(d.ingresos)}" rx="3" class="pos-fill">
                <title>Ingresos: ${moneda.format(d.ingresos)}</title></rect>
            <rect x="${x + 2}" y="${y(d.gastos)}" width="${barra}" height="${H - pad.b - y(d.gastos)}" rx="3" class="neg-fill">
                <title>Gastos: ${moneda.format(d.gastos)}</title></rect>
            <text x="${x}" y="${H - 8}" text-anchor="middle" class="${d.mes === estado.mes ? 'activo' : ''}">${nombreMes(d.mes)}</text>`;
    }).join('');

    $('#chartEvolucion').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Ingresos y gastos por mes">${lineas}${barras}</svg>`;
}

function renderTabla() {
    const tbody = $('#tablaTransacciones');
    if (!estado.transacciones.length) {
        tbody.innerHTML = '<tr><td colspan="5" class="vacio">No hay transacciones para mostrar.</td></tr>';
        return;
    }
    tbody.innerHTML = estado.transacciones.map((t) => `
        <tr>
            <td>${new Date(`${t.fecha}T00:00`).toLocaleDateString('es-AR', { day: '2-digit', month: 'short' })}</td>
            <td>${escapar(t.descripcion)}</td>
            <td><span class="chip" style="--c:${t.color}">${escapar(t.categoria)}</span></td>
            <td class="num ${t.tipo === 'ingreso' ? 'pos' : 'neg'}">${t.tipo === 'ingreso' ? '+' : '−'} ${moneda.format(t.monto)}</td>
            <td class="acciones-fila">
                <button class="icon-btn" data-editar="${t.id}" aria-label="Editar">✎</button>
                <button class="icon-btn" data-eliminar="${t.id}" aria-label="Eliminar">🗑</button>
            </td>
        </tr>`).join('');
}

// ------------------------------------------------------------------ carga de datos
function filtrosActuales() {
    const p = { mes: estado.mes };
    if ($('#filtroTipo').value) p.tipo = $('#filtroTipo').value;
    if ($('#busqueda').value.trim()) p.q = $('#busqueda').value.trim();
    return p;
}

async function cargarTransacciones() {
    estado.transacciones = await api.transacciones(filtrosActuales());
    renderTabla();
    $('#btnExportar').href = `/api/transacciones/exportar?${new URLSearchParams(filtrosActuales())}`;
}

async function cargarTodo() {
    $('#mes').value = estado.mes;
    try {
        const [resumen] = await Promise.all([api.resumen(estado.mes), cargarTransacciones()]);
        renderResumen(resumen);
    } catch (err) {
        toast(err.message, 'error');
    }
}

// ------------------------------------------------------------------ formulario
const modal = $('#modal');
const form = $('#formTransaccion');

function actualizarCategoriasSelect(tipo, seleccion) {
    form.categoria_id.innerHTML = estado.categorias
        .filter((c) => c.tipo === tipo)
        .map((c) => `<option value="${c.id}" ${c.id === seleccion ? 'selected' : ''}>${escapar(c.nombre)}</option>`)
        .join('');
}

function abrirModal(t = null) {
    estado.editandoId = t?.id ?? null;
    $('#modalTitulo').textContent = t ? 'Editar transacción' : 'Nueva transacción';
    form.reset();
    $('#formError').hidden = true;
    const tipo = t?.tipo ?? 'gasto';
    form.querySelector(`input[name=tipo][value=${tipo}]`).checked = true;
    form.descripcion.value = t?.descripcion ?? '';
    form.monto.value = t?.monto ?? '';
    form.fecha.value = t?.fecha ?? hoyISO();
    actualizarCategoriasSelect(tipo, t?.categoria_id);
    modal.showModal();
    form.descripcion.focus();
}

form.addEventListener('change', (ev) => {
    if (ev.target.name === 'tipo') actualizarCategoriasSelect(ev.target.value);
});

form.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    if (!form.checkValidity()) {
        form.reportValidity();
        return;
    }
    const datos = Object.fromEntries(new FormData(form));
    datos.monto = Number(datos.monto);
    datos.categoria_id = Number(datos.categoria_id);
    try {
        if (estado.editandoId) {
            await api.actualizar(estado.editandoId, datos);
            toast('Transacción actualizada');
        } else {
            await api.crear(datos);
            toast('Transacción creada');
        }
        modal.close();
        estado.mes = datos.fecha.slice(0, 7);
        cargarTodo();
    } catch (err) {
        const el = $('#formError');
        el.textContent = err.detalles ? Object.values(err.detalles).join(' ') : err.message;
        el.hidden = false;
    }
});

$('#btnCancelar').addEventListener('click', () => modal.close());
$('#btnNueva').addEventListener('click', () => abrirModal());

// ------------------------------------------------------------------ eventos
$('#tablaTransacciones').addEventListener('click', async (ev) => {
    const editar = ev.target.closest('[data-editar]');
    const eliminar = ev.target.closest('[data-eliminar]');
    if (editar) {
        abrirModal(estado.transacciones.find((t) => t.id === Number(editar.dataset.editar)));
    } else if (eliminar && confirm('¿Eliminar esta transacción?')) {
        await api.eliminar(eliminar.dataset.eliminar);
        toast('Transacción eliminada');
        cargarTodo();
    }
});

$('#mes').addEventListener('change', (ev) => { if (ev.target.value) { estado.mes = ev.target.value; cargarTodo(); } });
$('#mesAnterior').addEventListener('click', () => { estado.mes = sumarMeses(estado.mes, -1); cargarTodo(); });
$('#mesSiguiente').addEventListener('click', () => { estado.mes = sumarMeses(estado.mes, 1); cargarTodo(); });
$('#filtroTipo').addEventListener('change', cargarTransacciones);
$('#busqueda').addEventListener('input', debounce(cargarTransacciones));

// ------------------------------------------------------------------ inicio
(async () => {
    estado.categorias = await api.categorias();
    cargarTodo();
})();
