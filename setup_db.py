import sqlite3
import os
import random
from datetime import datetime, timedelta


def crear_bd():
    """Crea la base de datos y las tablas 'clientes' y 'cuenta_corriente' si no existen."""
    try:
        conexion = sqlite3.connect("cuenta_corriente.db")
        cursor = conexion.cursor()

        cursor.execute("""
        CREATE TABLE clientes(
            numero_cliente INTEGER PRIMARY KEY,
            nombre VARCHAR(100) NOT NULL,
            cuit VARCHAR(20) NOT NULL
        )
        """)

        cursor.execute("""
        CREATE TABLE cuenta_corriente(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero_cliente INTEGER NOT NULL,
            fecha DATE NOT NULL,
            nrocomprobante VARCHAR(20) NOT NULL,
            detalle VARCHAR(200) NOT NULL,
            debe DECIMAL(10,2) DEFAULT 0,
            haber DECIMAL(10,2) DEFAULT 0,
            FOREIGN KEY(numero_cliente) REFERENCES clientes(numero_cliente)
        )
        """)

        conexion.commit()
        print("Tablas 'clientes' y 'cuenta_corriente' creadas correctamente.")

    except sqlite3.OperationalError:
        print("Las tablas ya existen.")
    finally:
        if 'conexion' in locals() and conexion:
            conexion.close()


def sembrar_datos():
    """Inserta 10 clientes y 6 movimientos por cliente (factura/recibo intercalados)."""
    clientes = [
        (1, "Juan Perez", "20-30123456-7"),
        (2, "Maria Garcia", "20-30234567-8"),
        (3, "Carlos Lopez", "20-30345678-9"),
        (4, "Ana Martinez", "20-30456789-0"),
        (5, "Pedro Rodriguez", "20-30567890-1"),
        (6, "Laura Fernandez", "20-30678901-2"),
        (7, "Diego Sanchez", "20-30789012-3"),
        (8, "Sofia Ramirez", "20-30890123-4"),
        (9, "Martin Torres", "20-30901234-5"),
        (10, "Lucia Morales", "20-31012345-6"),
    ]

    movimientos = []
    comprobante_id = 1000
    fecha_base = datetime(2025, 1, 1)

    for cliente in clientes:
        num_cliente = cliente[0]
        fecha_cliente = fecha_base + timedelta(days=random.randint(0, 30))

        for i in range(6):
            dia_movimiento = fecha_cliente + timedelta(days=i * 15)
            mes = dia_movimiento.month
            anio = dia_movimiento.year

            importe = round(random.uniform(5000, 50000), 2)

            if i % 2 == 0:
                tipo = "Factura"
                nro_comp = f"A-{comprobante_id}"
                detalle = f"Factura venta mes {mes:02d}/{anio}"
                debe = importe
                haber = 0
            else:
                tipo = "Recibo"
                nro_comp = f"R-{comprobante_id}"
                detalle = f"Recibo pago ref {nro_comp.replace('R', 'A')}"
                debe = 0
                haber = importe

            movimientos.append((num_cliente, dia_movimiento.strftime("%Y-%m-%d"), nro_comp, detalle, debe, haber))
            comprobante_id += 1

    try:
        conexion = sqlite3.connect("cuenta_corriente.db")
        cursor = conexion.cursor()

        cursor.execute("SELECT COUNT(*) FROM clientes")
        if cursor.fetchone()[0] > 0:
            print("La base de datos ya tiene datos. No se insertan duplicados.")
            conexion.close()
            return

        cursor.executemany("INSERT INTO clientes (numero_cliente, nombre, cuit) VALUES (?, ?, ?)", clientes)
        conexion.commit()
        print(f"Insertados {len(clientes)} clientes.")

        cursor.executemany("INSERT INTO cuenta_corriente (numero_cliente, fecha, nrocomprobante, detalle, debe, haber) VALUES (?, ?, ?, ?, ?, ?)", movimientos)
        conexion.commit()
        print(f"Insertados {len(movimientos)} movimientos en cuenta corriente.")

    except Exception as e:
        print(f"Error al sembrar datos: {e}")
    finally:
        if 'conexion' in locals() and conexion:
            conexion.close()


if __name__ == "__main__":
    print("=== Configuracion de base de datos ===")
    crear_bd()
    sembrar_datos()
    print("=== Proceso completado ===")
