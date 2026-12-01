import mysql.connector
from contextlib import contextmanager

DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': 'Lunitaoj1110',
    'database': 'academico'
}

@contextmanager
def obtener_cursor():
    conexion = mysql.connector.connect(**DB_CONFIG)
    cursor = None

    try:
        cursor = conexion.cursor(dictionary=True)
        yield cursor
        conexion.commit()

    except Exception:
        conexion.rollback()
        raise

    finally:
        if cursor:
            cursor.close()
        conexion.close()


# LISTAR CARRERAS Y CONTAR ESTUDIANTES
def listar_carreras():
    with obtener_cursor() as cursor:
        sql = """
            SELECT c.id, c.nombre, c.descripcion,
                   COUNT(e.id) AS cantidad_estudiantes
            FROM carreras c
            LEFT JOIN estudiantes e
                ON c.id = e.carrera_id
            GROUP BY c.id, c.nombre, c.descripcion
            ORDER BY c.nombre
        """
        cursor.execute(sql)
        return cursor.fetchall()


# OBTENER UNA CARRERA POR ID
def obtener_carrera(id):
    with obtener_cursor() as cursor:
        sql = "SELECT * FROM carreras WHERE id = %s"
        cursor.execute(sql, (id,))
        return cursor.fetchone()


# LISTAR CARRERAS PARA EL SELECT
def obtener_carreras_combo():
    with obtener_cursor() as cursor:
        sql = "SELECT id, nombre FROM carreras ORDER BY nombre"
        cursor.execute(sql)
        return cursor.fetchall()


# VERIFICAR SI EXISTE UNA CARRERA
def carrera_existe(id):
    with obtener_cursor() as cursor:
        sql = "SELECT id FROM carreras WHERE id = %s"
        cursor.execute(sql, (id,))
        return cursor.fetchone() is not None


# CREAR CARRERA
def crear_carrera(nombre, descripcion):
    with obtener_cursor() as cursor:
        sql = """
            INSERT INTO carreras (nombre, descripcion)
            VALUES (%s, %s)
        """
        cursor.execute(sql, (nombre, descripcion))
        return cursor.lastrowid


# EDITAR CARRERA
def actualizar_carrera(id, nombre, descripcion):
    with obtener_cursor() as cursor:
        sql = """
            UPDATE carreras
            SET nombre = %s, descripcion = %s
            WHERE id = %s
        """
        cursor.execute(sql, (nombre, descripcion, id))
        return True


# ELIMINAR CARRERA
def eliminar_carrera(id):
    with obtener_cursor() as cursor:

        sql = """
            SELECT COUNT(*) AS cantidad
            FROM estudiantes
            WHERE carrera_id = %s
        """
        cursor.execute(sql, (id,))
        resultado = cursor.fetchone()

        if resultado['cantidad'] > 0:
            return False

        sql = "DELETE FROM carreras WHERE id = %s"
        cursor.execute(sql, (id,))

        return cursor.rowcount > 0


# LISTAR ESTUDIANTES
def listar_estudiantes(busqueda='', carrera_id=None,
                       limite=5, offset=0):

    condiciones = []
    parametros = []

    if busqueda:
        condiciones.append(
            "(e.apellido LIKE %s OR e.correo LIKE %s)"
        )
        parametros.extend([
            '%' + busqueda + '%',
            '%' + busqueda + '%'
        ])

    if carrera_id:
        condiciones.append("e.carrera_id = %s")
        parametros.append(carrera_id)

    where = ""

    if condiciones:
        where = "WHERE " + " AND ".join(condiciones)

    with obtener_cursor() as cursor:

        sql_count = f"""
            SELECT COUNT(*) AS total
            FROM estudiantes e
            {where}
        """

        cursor.execute(sql_count, tuple(parametros))
        total = cursor.fetchone()['total']

        sql = f"""
            SELECT e.id, e.nombre, e.apellido,
                   e.correo, e.carrera_id,
                   c.nombre AS carrera_nombre
            FROM estudiantes e
            INNER JOIN carreras c
                ON e.carrera_id = c.id
            {where}
            ORDER BY e.apellido, e.nombre
            LIMIT %s OFFSET %s
        """

        parametros_lista = parametros + [limite, offset]

        cursor.execute(sql, tuple(parametros_lista))
        estudiantes = cursor.fetchall()

        return {
            'estudiantes': estudiantes,
            'total': total
        }


# OBTENER UN ESTUDIANTE POR ID
def obtener_estudiante(id):
    with obtener_cursor() as cursor:
        sql = """
            SELECT e.*, c.nombre AS carrera
            FROM estudiantes e
            INNER JOIN carreras c
                ON e.carrera_id = c.id
            WHERE e.id = %s
        """
        cursor.execute(sql, (id,))
        return cursor.fetchone()


# LISTAR ESTUDIANTES DE UNA CARRERA
def obtener_estudiantes_carrera(carrera_id):
    with obtener_cursor() as cursor:
        sql = """
            SELECT *
            FROM estudiantes
            WHERE carrera_id = %s
            ORDER BY apellido, nombre
        """
        cursor.execute(sql, (carrera_id,))
        return cursor.fetchall()


# CREAR ESTUDIANTE
def crear_estudiante(nombre, apellido, correo, carrera_id):
    with obtener_cursor() as cursor:
        sql = """
            INSERT INTO estudiantes
            (nombre, apellido, correo, carrera_id)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(
            sql,
            (nombre, apellido, correo, carrera_id)
        )
        return cursor.lastrowid


# EDITAR ESTUDIANTE
def actualizar_estudiante(id, nombre, apellido,
                          correo, carrera_id):
    with obtener_cursor() as cursor:
        sql = """
            UPDATE estudiantes
            SET nombre = %s,
                apellido = %s,
                correo = %s,
                carrera_id = %s
            WHERE id = %s
        """
        cursor.execute(
            sql,
            (nombre, apellido, correo, carrera_id, id)
        )
        return True


# ELIMINAR ESTUDIANTE
def eliminar_estudiante(id):
    with obtener_cursor() as cursor:
        sql = "DELETE FROM estudiantes WHERE id = %s"
        cursor.execute(sql, (id,))
        return cursor.rowcount > 0