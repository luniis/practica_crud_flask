from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, abort
)
import mysql.connector
import re
import db

app = Flask(__name__)
app.secret_key = 'clave_practica_crud_flask'

def validar_correo(correo):
    patron = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return re.match(patron, correo) is not None


def validar_carrera(nombre, descripcion):
    errores = []

    if not nombre:
        errores.append('El nombre de la carrera es obligatorio.')

    if len(nombre) > 100:
        errores.append('El nombre no puede superar 100 caracteres.')

    if len(descripcion) > 255:
        errores.append('La descripcion no puede superar 255 caracteres.')

    return errores


def validar_estudiante(nombre, apellido, correo, carrera_id):
    errores = []

    if not nombre:
        errores.append('El nombre es obligatorio.')

    if not apellido:
        errores.append('El apellido es obligatorio.')

    if not correo:
        errores.append('El correo es obligatorio.')
    elif not validar_correo(correo):
        errores.append('El formato del correo no es valido.')

    if len(nombre) > 80:
        errores.append('El nombre no puede superar 80 caracteres.')

    if len(apellido) > 80:
        errores.append('El apellido no puede superar 80 caracteres.')

    if len(correo) > 120:
        errores.append('El correo no puede superar 120 caracteres.')

    if not carrera_id:
        errores.append('Debe seleccionar una carrera.')
    else:
        try:
            if not db.carrera_existe(int(carrera_id)):
                errores.append('La carrera seleccionada no existe.')
        except ValueError:
            errores.append('La carrera seleccionada no es valida.')

    return errores


@app.route('/')
def inicio():
    return redirect(url_for('listar_carreras'))

# LISTAR CARRERAS
@app.route('/carreras')
def listar_carreras():
    carreras = db.listar_carreras()

    return render_template(
        'carreras/lista.html',
        carreras=carreras
    )


# CREAR CARRERA
@app.route('/carreras/nueva', methods=['GET', 'POST'])
def crear_carrera():

    if request.method == 'POST':

        nombre = request.form.get('nombre', '').strip()
        descripcion = request.form.get('descripcion', '').strip()

        errores = validar_carrera(nombre, descripcion)

        if errores:
            for error in errores:
                flash(error, 'danger')

            return render_template(
                'carreras/form.html',
                carrera=None
            )

        try:
            db.crear_carrera(nombre, descripcion)

            flash('Carrera creada correctamente.', 'success')
            return redirect(url_for('listar_carreras'))

        except mysql.connector.IntegrityError:
            flash('Ya existe una carrera con ese nombre.', 'danger')

        except Exception:
            flash('Ocurrio un error al crear la carrera.', 'danger')

    return render_template(
        'carreras/form.html',
        carrera=None
    )


# EDITAR CARRERA
@app.route('/carreras/<int:id>/editar', methods=['GET', 'POST'])
def editar_carrera(id):

    carrera = db.obtener_carrera(id)

    if not carrera:
        abort(404)

    if request.method == 'POST':

        nombre = request.form.get('nombre', '').strip()
        descripcion = request.form.get('descripcion', '').strip()

        errores = validar_carrera(nombre, descripcion)

        if errores:
            for error in errores:
                flash(error, 'danger')

            carrera['nombre'] = nombre
            carrera['descripcion'] = descripcion

            return render_template(
                'carreras/form.html',
                carrera=carrera
            )

        try:
            db.actualizar_carrera(id, nombre, descripcion)

            flash('Carrera actualizada correctamente.', 'success')
            return redirect(url_for('listar_carreras'))

        except mysql.connector.IntegrityError:
            flash('Ya existe otra carrera con ese nombre.', 'danger')

        except Exception:
            flash('Ocurrio un error al actualizar la carrera.', 'danger')

        carrera['nombre'] = nombre
        carrera['descripcion'] = descripcion

    return render_template(
        'carreras/form.html',
        carrera=carrera
    )


# ELIMINAR CARRERA
@app.route('/carreras/<int:id>/eliminar', methods=['POST'])
def eliminar_carrera(id):

    carrera = db.obtener_carrera(id)

    if not carrera:
        abort(404)

    try:
        resultado = db.eliminar_carrera(id)

        if resultado:
            flash('Carrera eliminada correctamente.', 'success')
        else:
            flash(
                'No se puede eliminar la carrera porque tiene estudiantes asociados.',
                'warning'
            )

    except Exception:
        flash('Ocurrio un error al eliminar la carrera.', 'danger')

    return redirect(url_for('listar_carreras'))


# DETALLE DE CARRERA
@app.route('/carreras/<int:id>')
def detalle_carrera(id):

    carrera = db.obtener_carrera(id)

    if not carrera:
        abort(404)

    estudiantes = db.obtener_estudiantes_carrera(id)

    return render_template(
        'carreras/detalle.html',
        carrera=carrera,
        estudiantes=estudiantes
    )

# LISTAR ESTUDIANTES
@app.route('/estudiantes')
def listar_estudiantes():

    busqueda = request.args.get('busqueda', '').strip()
    carrera_id = request.args.get('carrera_id', '').strip()

    try:
        pagina = max(1, int(request.args.get('pagina', 1)))
    except ValueError:
        pagina = 1

    if carrera_id:
        try:
            int(carrera_id)
        except ValueError:
            carrera_id = ''

    limite = 5
    offset = (pagina - 1) * limite

    resultado = db.listar_estudiantes(
        busqueda,
        int(carrera_id) if carrera_id else None,
        limite,
        offset
    )

    estudiantes = resultado['estudiantes']
    total = resultado['total']

    total_paginas = (total + limite - 1) // limite

    if total_paginas > 0 and pagina > total_paginas:
        pagina = total_paginas

        offset = (pagina - 1) * limite

        resultado = db.listar_estudiantes(
            busqueda,
            int(carrera_id) if carrera_id else None,
            limite,
            offset
        )

        estudiantes = resultado['estudiantes']

    carreras = db.obtener_carreras_combo()

    return render_template(
        'estudiantes/lista.html',
        estudiantes=estudiantes,
        carreras=carreras,
        busqueda=busqueda,
        carrera_id=carrera_id,
        pagina=pagina,
        total_paginas=total_paginas,
        total=total
    )


# CREAR ESTUDIANTE
@app.route('/estudiantes/nuevo', methods=['GET', 'POST'])
def crear_estudiante():

    carreras = db.obtener_carreras_combo()

    if request.method == 'POST':

        nombre = request.form.get('nombre', '').strip()
        apellido = request.form.get('apellido', '').strip()
        correo = request.form.get('correo', '').strip()
        carrera_id = request.form.get('carrera_id', '').strip()

        errores = validar_estudiante(
            nombre, apellido, correo, carrera_id
        )

        if errores:
            for error in errores:
                flash(error, 'danger')

            return render_template(
                'estudiantes/form.html',
                estudiante=None,
                carreras=carreras
            )

        try:
            db.crear_estudiante(
                nombre,
                apellido,
                correo,
                int(carrera_id)
            )

            flash('Estudiante registrado correctamente.', 'success')
            return redirect(url_for('listar_estudiantes'))

        except mysql.connector.IntegrityError:
            flash('El correo ingresado ya esta registrado.', 'danger')

        except Exception:
            flash('Ocurrio un error al registrar el estudiante.', 'danger')

    return render_template(
        'estudiantes/form.html',
        estudiante=None,
        carreras=carreras
    )


# EDITAR ESTUDIANTE
@app.route('/estudiantes/<int:id>/editar', methods=['GET', 'POST'])
def editar_estudiante(id):

    estudiante = db.obtener_estudiante(id)

    if not estudiante:
        abort(404)

    carreras = db.obtener_carreras_combo()

    if request.method == 'POST':

        nombre = request.form.get('nombre', '').strip()
        apellido = request.form.get('apellido', '').strip()
        correo = request.form.get('correo', '').strip()
        carrera_id = request.form.get('carrera_id', '').strip()

        errores = validar_estudiante(
            nombre, apellido, correo, carrera_id
        )

        if errores:
            for error in errores:
                flash(error, 'danger')

            estudiante.update({
                'nombre': nombre,
                'apellido': apellido,
                'correo': correo,
                'carrera_id': carrera_id
            })

            return render_template(
                'estudiantes/form.html',
                estudiante=estudiante,
                carreras=carreras
            )

        try:
            db.actualizar_estudiante(
                id,
                nombre,
                apellido,
                correo,
                int(carrera_id)
            )

            flash('Estudiante actualizado correctamente.', 'success')
            return redirect(url_for('listar_estudiantes'))

        except mysql.connector.IntegrityError:
            flash('El correo ingresado ya pertenece a otro estudiante.', 'danger')

        except Exception:
            flash('Ocurrio un error al actualizar el estudiante.', 'danger')

        estudiante.update({
            'nombre': nombre,
            'apellido': apellido,
            'correo': correo,
            'carrera_id': carrera_id
        })

    return render_template(
        'estudiantes/form.html',
        estudiante=estudiante,
        carreras=carreras
    )


# ELIMINAR ESTUDIANTE
@app.route('/estudiantes/<int:id>/eliminar', methods=['POST'])
def eliminar_estudiante(id):

    estudiante = db.obtener_estudiante(id)

    if not estudiante:
        abort(404)

    try:
        resultado = db.eliminar_estudiante(id)

        if resultado:
            flash('Estudiante eliminado correctamente.', 'success')
        else:
            flash('No se pudo eliminar el estudiante.', 'danger')

    except Exception:
        flash('Ocurrio un error al eliminar el estudiante.', 'danger')

    return redirect(url_for('listar_estudiantes'))


# PAGINA PERSONALIZADA 404
@app.errorhandler(404)
def pagina_no_encontrada(error):
    return render_template('404.html'), 404

if __name__ == '__main__':
    app.run(debug=True)
