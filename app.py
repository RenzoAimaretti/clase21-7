import streamlit as st
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from fpdf import FPDF
import os
from datetime import datetime


# ─── Configuracion ───────────────────────────────────

DB_PATH = "cuenta_corriente.db"
EXPORT_DIR = "export"


def get_db():
    """Obtiene una conexion a la base de datos."""
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def get_clientes():
    """Retorna la lista de todos los clientes."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT numero_cliente, nombre, cuit FROM clientes ORDER BY numero_cliente")
    clientes = cursor.fetchall()
    db.close()
    return clientes


def get_cuenta_corriente(numero_cliente):
    """Retorna los movimientos de cuenta corriente de un cliente con saldo acumulado."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT fecha, nrocomprobante, detalle, debe, haber
        FROM cuenta_corriente
        WHERE numero_cliente = ?
        ORDER BY fecha ASC, id ASC
    """, (numero_cliente,))
    movimientos = cursor.fetchall()
    db.close()

    datos = []
    saldo = 0
    for m in movimientos:
        saldo += m['debe'] - m['haber']
        datos.append({
            "Fecha": m['fecha'],
            "Nro Comprobante": m['nrocomprobante'],
            "Detalle": m['detalle'],
            "Debe": m['debe'],
            "Haber": m['haber'],
            "Saldo": round(saldo, 2),
        })
    return datos


def get_movimientos_por_mes():
    """Retorna la cantidad de facturas por mes (todos los clientes)."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT strftime('%m', fecha) AS mes, COUNT(*) AS cantidad
        FROM cuenta_corriente
        WHERE nrocomprobante LIKE 'A-%'
        GROUP BY mes
        ORDER BY mes ASC
    """)
    datos = cursor.fetchall()
    db.close()
    return datos


# ─── Exportar PDF ─────────────────────────────────────

def exportar_pdf(nombre_cliente, datos):
    """Genera un PDF con la cuenta corriente del cliente."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, f"Cuenta Corriente - {nombre_cliente}", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 8, f"Fecha de emision: {datetime.now().strftime('%d/%m/%Y %H:%M')}", ln=True)
    pdf.ln(5)

    col_widths = [25, 30, 55, 25, 25, 25]
    headers = ["Fecha", "Comprobante", "Detalle", "Debe", "Haber", "Saldo"]

    pdf.set_font("Arial", "B", 9)
    for i, h in enumerate(headers):
        pdf.cell(col_widths[i], 8, h, border=1, align="C")
    pdf.ln()

    pdf.set_font("Arial", "", 9)
    for fila in datos:
        pdf.cell(col_widths[0], 7, str(fila["Fecha"]), border=1, align="C")
        pdf.cell(col_widths[1], 7, str(fila["Nro Comprobante"]), border=1, align="C")
        pdf.cell(col_widths[2], 7, str(fila["Detalle"]), border=1, align="L")
        pdf.cell(col_widths[3], 7, f"{fila['Debe']:.2f}", border=1, align="R")
        pdf.cell(col_widths[4], 7, f"{fila['Haber']:.2f}", border=1, align="R")
        pdf.cell(col_widths[5], 7, f"{fila['Saldo']:.2f}", border=1, align="R")
        pdf.ln()

    if datos:
        ultimo = datos[-1]
        pdf.ln(5)
        pdf.set_font("Arial", "B", 11)
        pdf.cell(0, 8, f"Saldo final: ${ultimo['Saldo']:.2f}", ln=True)

    os.makedirs(EXPORT_DIR, exist_ok=True)
    nombre_archivo = f"cuenta_corriente_{nombre_cliente.replace(' ', '_')}.pdf"
    ruta = os.path.join(EXPORT_DIR, nombre_archivo)
    pdf.output(ruta)
    return ruta


# ─── Exportar Excel ───────────────────────────────────

def exportar_excel(nombre_cliente, datos):
    """Genera un Excel con la cuenta corriente del cliente."""
    df = pd.DataFrame(datos)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    nombre_archivo = f"cuenta_corriente_{nombre_cliente.replace(' ', '_')}.xlsx"
    ruta = os.path.join(EXPORT_DIR, nombre_archivo)
    df.to_excel(ruta, index=False, sheet_name="Cuenta Corriente")
    return ruta


# ─── Grafico mensual ─────────────────────────────────

def generar_grafico():
    """Genera un grafico de barras de facturas mensuales."""
    datos = get_movimientos_por_mes()

    meses_map = {
        "01": "Ene", "02": "Feb", "03": "Mar", "04": "Abr",
        "05": "May", "06": "Jun", "07": "Jul", "08": "Ago",
        "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dic"
    }

    meses = []
    cantidades = []
    for d in datos:
        meses.append(meses_map.get(d['mes'], d['mes']))
        cantidades.append(d['cantidad'])

    fig, ax = plt.subplots(figsize=(10, 5))
    barras = ax.bar(meses, cantidades, color="#c0392b", edgecolor="#e74c3c", linewidth=0.8)

    for barra, cant in zip(barras, cantidades):
        ax.text(barra.get_x() + barra.get_width() / 2, barra.get_height() + 0.1,
                str(cant), ha='center', va='bottom', fontsize=10, fontweight='bold')

    ax.set_xlabel("Mes", fontsize=12)
    ax.set_ylabel("Cantidad de Facturas", fontsize=12)
    ax.set_title("Facturacion Mensual - Todos los Clientes", fontsize=14, fontweight='bold')
    ax.set_ylim(0, max(cantidades) + 2 if cantidades else 10)
    ax.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    return fig


# ─── App Streamlit ────────────────────────────────────

st.set_page_config(page_title="Cuenta Corriente", layout="wide")
st.title("Sistema de Cuenta Corriente")

if not os.path.exists(DB_PATH):
    st.error("No se encontro la base de datos. Ejecuta primero: python setup_db.py")
    st.stop()

clientes = get_clientes()
opciones = {f"{c['numero_cliente']} - {c['nombre']} ({c['cuit']})": c['numero_cliente'] for c in clientes}

opcion_seleccionada = st.selectbox("Seleccionar cliente:", list(opciones.keys()))
numero_cliente = opciones[opcion_seleccionada]

# Tarea 2: Mostrar cuenta corriente
st.subheader(f"Cuenta Corriente de {opcion_seleccionada.split(' - ')[1].split(' (')[0]}")
datos = get_cuenta_corriente(numero_cliente)

if datos:
    df = pd.DataFrame(datos)
    st.dataframe(df, width="stretch", hide_index=True)

    saldo_final = datos[-1]['Saldo']
    st.metric("Saldo Final", f"${saldo_final:,.2f}")

    col1, col2 = st.columns(2)

    # Tarea 3: Exportar PDF y Excel
    with col1:
        if st.button("Exportar PDF"):
            ruta_pdf = exportar_pdf(opcion_seleccionada.split(' - ')[1].split(' (')[0], datos)
            st.success(f"PDF guardado en: {ruta_pdf}")

    with col2:
        if st.button("Exportar Excel"):
            ruta_excel = exportar_excel(opcion_seleccionada.split(' - ')[1].split(' (')[0], datos)
            st.success(f"Excel guardado en: {ruta_excel}")

    # Tarea 4: Grafico mensual
    st.divider()
    if st.button("Ver grafico de facturacion mensual"):
        fig = generar_grafico()
        st.pyplot(fig)
else:
    st.warning("Este cliente no tiene movimientos en cuenta corriente.")
