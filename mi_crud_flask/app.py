from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import os
import hashlib
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'mi_clave_secreta_super_segura_123'

# Función para inicializar la base de datos
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    try:
        # Tabla de usuarios (existente)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                telefono TEXT,
                rol TEXT DEFAULT 'usuario'
            )
        ''')
        
        # Tabla de credenciales (existente)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS credenciales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                rol TEXT DEFAULT 'usuario',
                usuario_id INTEGER,
                FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
            )
        ''')
        
        # Tabla de perfiles (existente)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS perfiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                nombre_perfil TEXT NOT NULL,
                direccion TEXT,
                fecha DATE,
                descripcion TEXT,
                fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE
            )
        ''')
        
        # Crear usuario administrador por defecto si no existe
        cursor.execute("SELECT * FROM credenciales WHERE email = 'admin@example.com'")
        admin_exists = cursor.fetchone()
        
        if not admin_exists:
            # Crear usuario administrador
            cursor.execute('INSERT INTO usuarios (nombre, email, telefono, rol) VALUES (?, ?, ?, ?)',
                          ('Administrador', 'admin@example.com', '123456789', 'admin'))
            
            # Crear credenciales para administrador (password: admin123)
            password_hash = hashlib.sha256('admin123'.encode()).hexdigest()
            cursor.execute('INSERT INTO credenciales (email, password, rol, usuario_id) VALUES (?, ?, ?, ?)',
                          ('admin@example.com', password_hash, 'admin', 1))
        
        conn.commit()
        print("✅ Base de datos inicializada correctamente")
        
    except Exception as e:
        print(f"❌ Error inicializando base de datos: {e}")
        conn.rollback()
    finally:
        conn.close()

# Función para verificar si el usuario está logueado
def login_required(roles_permitidos=None):
    if roles_permitidos is None:
        roles_permitidos = ['admin', 'usuario']
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('🔐 Debes iniciar sesión para acceder a esta página', 'warning')
                return redirect(url_for('login'))
            
            if session.get('rol') not in roles_permitidos:
                flash('⛔ No tienes permisos para acceder a esta página', 'danger')
                return redirect(url_for('inicio'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Ruta principal redirige a la página de inicio
@app.route('/')
def index():
    return redirect(url_for('inicio'))

# Ruta para login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('inicio'))
    
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT c.*, u.nombre 
            FROM credenciales c 
            LEFT JOIN usuarios u ON c.usuario_id = u.id 
            WHERE c.email = ? AND c.password = ?
        ''', (email, password_hash))
        
        usuario = cursor.fetchone()
        conn.close()
        
        if usuario:
            session['user_id'] = usuario[0]
            session['email'] = usuario[1]
            session['rol'] = usuario[3]
            session['nombre'] = usuario[5] or 'Usuario'
            
            flash(f'✅ ¡Bienvenido {session["nombre"]}!', 'success')
            return redirect(url_for('inicio'))
        else:
            flash('❌ Email o contraseña incorrectos', 'danger')
    
    return render_template('login.html')

# Ruta para logout
@app.route('/logout')
def logout():
    session.clear()
    flash('👋 ¡Sesión cerrada correctamente!', 'info')
    return redirect(url_for('inicio'))

# Ruta para la página de bienvenida
@app.route('/inicio')
def inicio():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM usuarios')
    total_usuarios = cursor.fetchone()[0]
    conn.close()
    return render_template('inicio.html', total_usuarios=total_usuarios)

# Ruta para gestión de usuarios
@app.route('/usuarios')
@login_required(['admin', 'usuario'])
def gestion_usuarios():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM usuarios')
    usuarios = cursor.fetchall()
    conn.close()
    return render_template('index.html', usuarios=usuarios)

# Ruta para agregar nuevo usuario (solo admin) - ACTUALIZADA CON CONTRASEÑA
@app.route('/agregar', methods=['GET', 'POST'])
@login_required(['admin'])
def agregar_usuario():
    if request.method == 'POST':
        nombre = request.form['nombre']
        email = request.form['email']
        telefono = request.form['telefono']
        rol = request.form['rol']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        # Validar que las contraseñas coincidan
        if password != confirm_password:
            flash('❌ Las contraseñas no coinciden', 'danger')
            return render_template('agregar.html')
        
        # Validar longitud de contraseña
        if len(password) < 6:
            flash('❌ La contraseña debe tener al menos 6 caracteres', 'danger')
            return render_template('agregar.html')
        
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        try:
            # Insertar en tabla usuarios
            cursor.execute('INSERT INTO usuarios (nombre, email, telefono, rol) VALUES (?, ?, ?, ?)', 
                          (nombre, email, telefono, rol))
            
            usuario_id = cursor.lastrowid
            
            # Crear credenciales con la contraseña proporcionada
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            cursor.execute('INSERT INTO credenciales (email, password, rol, usuario_id) VALUES (?, ?, ?, ?)',
                          (email, password_hash, rol, usuario_id))
            
            conn.commit()
            flash('✅ Usuario agregado correctamente!', 'success')
            
        except sqlite3.IntegrityError:
            flash('❌ El email ya existe en el sistema', 'danger')
        finally:
            conn.close()
        
        return redirect(url_for('gestion_usuarios'))
    
    return render_template('agregar.html')

# Ruta para editar usuario (solo admin)
@app.route('/editar/<int:id>', methods=['GET', 'POST'])
@login_required(['admin'])
def editar_usuario(id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    if request.method == 'POST':
        nombre = request.form['nombre']
        email = request.form['email']
        telefono = request.form['telefono']
        rol = request.form['rol']
        
        try:
            cursor.execute('''
                UPDATE usuarios 
                SET nombre=?, email=?, telefono=?, rol=?
                WHERE id=?
            ''', (nombre, email, telefono, rol, id))
            
            cursor.execute('''
                UPDATE credenciales 
                SET email=?, rol=?
                WHERE usuario_id=?
            ''', (email, rol, id))
            
            conn.commit()
            flash('✏️ Usuario actualizado correctamente!', 'success')
            
        except sqlite3.IntegrityError:
            flash('❌ El email ya existe en el sistema', 'danger')
        finally:
            conn.close()
        
        return redirect(url_for('gestion_usuarios'))
    
    cursor.execute('SELECT * FROM usuarios WHERE id = ?', (id,))
    usuario = cursor.fetchone()
    conn.close()
    
    if usuario is None:
        flash('❌ Usuario no encontrado', 'danger')
        return redirect(url_for('gestion_usuarios'))
    
    return render_template('editar.html', usuario=usuario)

# Ruta para eliminar usuario (solo admin)
@app.route('/eliminar/<int:id>')
@login_required(['admin'])
def eliminar_usuario(id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM credenciales WHERE usuario_id = ?', (id,))
    cursor.execute('DELETE FROM usuarios WHERE id = ?', (id,))
    
    conn.commit()
    conn.close()
    
    flash('🗑️ Usuario eliminado correctamente!', 'danger')
    return redirect(url_for('gestion_usuarios'))

# =============================================
# RUTAS PARA GESTIÓN DE PERFILES (USUARIOS NORMALES)
# =============================================

# Ruta para ver los perfiles del usuario actual (SOLO USUARIOS NORMALES)
@app.route('/mis-perfiles')
@login_required(['usuario'])  # SOLO USUARIOS NORMALES
def mis_perfiles():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Obtener los perfiles del usuario actual
    cursor.execute('''
        SELECT * FROM perfiles 
        WHERE usuario_id = ? 
        ORDER BY fecha_creacion DESC
    ''', (session['user_id'],))
    
    perfiles = cursor.fetchall()
    conn.close()
    
    return render_template('mis_perfiles.html', perfiles=perfiles)

# Ruta para crear nuevo perfil (SOLO USUARIOS NORMALES)
@app.route('/crear-perfil', methods=['GET', 'POST'])
@login_required(['usuario'])  # SOLO USUARIOS NORMALES
def crear_perfil():
    if request.method == 'POST':
        nombre_perfil = request.form['nombre_perfil']
        direccion = request.form['direccion']
        fecha = request.form['fecha']
        descripcion = request.form['descripcion']
        
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO perfiles (usuario_id, nombre_perfil, direccion, fecha, descripcion)
                VALUES (?, ?, ?, ?, ?)
            ''', (session['user_id'], nombre_perfil, direccion, fecha, descripcion))
            
            conn.commit()
            flash('✅ ¡Perfil creado correctamente!', 'success')
            return redirect(url_for('mis_perfiles'))
            
        except Exception as e:
            flash('❌ Error al crear el perfil', 'danger')
        finally:
            conn.close()
    
    return render_template('crear_perfil.html')

# Ruta para editar perfil (SOLO USUARIOS NORMALES)
@app.route('/editar-perfil/<int:perfil_id>', methods=['GET', 'POST'])
@login_required(['usuario'])  # SOLO USUARIOS NORMALES
def editar_perfil(perfil_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Verificar que el perfil pertenece al usuario actual
    cursor.execute('SELECT * FROM perfiles WHERE id = ? AND usuario_id = ?', 
                   (perfil_id, session['user_id']))
    perfil = cursor.fetchone()
    
    if perfil is None:
        flash('❌ Perfil no encontrado o no tienes permisos', 'danger')
        conn.close()
        return redirect(url_for('mis_perfiles'))
    
    if request.method == 'POST':
        nombre_perfil = request.form['nombre_perfil']
        direccion = request.form['direccion']
        fecha = request.form['fecha']
        descripcion = request.form['descripcion']
        
        try:
            cursor.execute('''
                UPDATE perfiles 
                SET nombre_perfil=?, direccion=?, fecha=?, descripcion=?
                WHERE id=? AND usuario_id=?
            ''', (nombre_perfil, direccion, fecha, descripcion, perfil_id, session['user_id']))
            
            conn.commit()
            flash('✏️ ¡Perfil actualizado correctamente!', 'success')
            return redirect(url_for('mis_perfiles'))
            
        except Exception as e:
            flash('❌ Error al actualizar el perfil', 'danger')
        finally:
            conn.close()
    
    conn.close()
    return render_template('editar_perfil.html', perfil=perfil)

# Ruta para eliminar perfil (SOLO USUARIOS NORMALES)
@app.route('/eliminar-perfil/<int:perfil_id>')
@login_required(['usuario'])  # SOLO USUARIOS NORMALES
def eliminar_perfil(perfil_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Verificar que el perfil pertenece al usuario actual
    cursor.execute('SELECT * FROM perfiles WHERE id = ? AND usuario_id = ?', 
                   (perfil_id, session['user_id']))
    perfil = cursor.fetchone()
    
    if perfil is None:
        flash('❌ Perfil no encontrado o no tienes permisos', 'danger')
        conn.close()
        return redirect(url_for('mis_perfiles'))
    
    cursor.execute('DELETE FROM perfiles WHERE id = ? AND usuario_id = ?', 
                   (perfil_id, session['user_id']))
    
    conn.commit()
    conn.close()
    
    flash('🗑️ ¡Perfil eliminado correctamente!', 'danger')
    return redirect(url_for('mis_perfiles'))

# =============================================
# RUTAS PARA GESTIÓN DE PERFILES (ADMINISTRADOR)
# =============================================

# Ruta para ver perfiles de un usuario específico (ADMIN)
@app.route('/admin/perfiles-usuario/<int:usuario_id>')
@login_required(['admin'])
def admin_perfiles_usuario(usuario_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Obtener información del usuario
    cursor.execute('SELECT * FROM usuarios WHERE id = ?', (usuario_id,))
    usuario = cursor.fetchone()
    
    if usuario is None:
        flash('❌ Usuario no encontrado', 'danger')
        conn.close()
        return redirect(url_for('gestion_usuarios'))
    
    # Obtener los perfiles del usuario
    cursor.execute('''
        SELECT * FROM perfiles 
        WHERE usuario_id = ? 
        ORDER BY fecha_creacion DESC
    ''', (usuario_id,))
    
    perfiles = cursor.fetchall()
    conn.close()
    
    return render_template('admin_perfiles_usuario.html', usuario=usuario, perfiles=perfiles)

# Ruta para crear perfil para un usuario (ADMIN)
@app.route('/admin/crear-perfil-usuario/<int:usuario_id>', methods=['GET', 'POST'])
@login_required(['admin'])
def admin_crear_perfil_usuario(usuario_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Obtener información del usuario
    cursor.execute('SELECT * FROM usuarios WHERE id = ?', (usuario_id,))
    usuario = cursor.fetchone()
    
    if usuario is None:
        flash('❌ Usuario no encontrado', 'danger')
        conn.close()
        return redirect(url_for('gestion_usuarios'))
    
    if request.method == 'POST':
        nombre_perfil = request.form['nombre_perfil']
        direccion = request.form['direccion']
        fecha = request.form['fecha']
        descripcion = request.form['descripcion']
        
        try:
            cursor.execute('''
                INSERT INTO perfiles (usuario_id, nombre_perfil, direccion, fecha, descripcion)
                VALUES (?, ?, ?, ?, ?)
            ''', (usuario_id, nombre_perfil, direccion, fecha, descripcion))
            
            conn.commit()
            flash(f'✅ ¡Perfil creado correctamente para {usuario[1]}!', 'success')
            return redirect(url_for('admin_perfiles_usuario', usuario_id=usuario_id))
            
        except Exception as e:
            flash('❌ Error al crear el perfil', 'danger')
        finally:
            conn.close()
    
    conn.close()
    return render_template('admin_crear_perfil_usuario.html', usuario=usuario)

# Ruta para editar perfil de un usuario (ADMIN)
@app.route('/admin/editar-perfil-usuario/<int:perfil_id>', methods=['GET', 'POST'])
@login_required(['admin'])
def admin_editar_perfil_usuario(perfil_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Obtener información del perfil y usuario
    cursor.execute('''
        SELECT p.*, u.nombre, u.id as usuario_id
        FROM perfiles p
        JOIN usuarios u ON p.usuario_id = u.id
        WHERE p.id = ?
    ''', (perfil_id,))
    
    resultado = cursor.fetchone()
    
    if resultado is None:
        flash('❌ Perfil no encontrado', 'danger')
        conn.close()
        return redirect(url_for('gestion_usuarios'))
    
    perfil = resultado
    usuario_id = resultado[7]  # usuario_id está en la posición 7
    
    if request.method == 'POST':
        nombre_perfil = request.form['nombre_perfil']
        direccion = request.form['direccion']
        fecha = request.form['fecha']
        descripcion = request.form['descripcion']
        
        try:
            cursor.execute('''
                UPDATE perfiles 
                SET nombre_perfil=?, direccion=?, fecha=?, descripcion=?
                WHERE id=?
            ''', (nombre_perfil, direccion, fecha, descripcion, perfil_id))
            
            conn.commit()
            flash('✏️ ¡Perfil actualizado correctamente!', 'success')
            return redirect(url_for('admin_perfiles_usuario', usuario_id=usuario_id))
            
        except Exception as e:
            flash('❌ Error al actualizar el perfil', 'danger')
        finally:
            conn.close()
    
    conn.close()
    return render_template('admin_editar_perfil_usuario.html', perfil=perfil)

# Ruta para eliminar perfil de un usuario (ADMIN)
@app.route('/admin/eliminar-perfil-usuario/<int:perfil_id>')
@login_required(['admin'])
def admin_eliminar_perfil_usuario(perfil_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Obtener información del perfil para redirigir correctamente
    cursor.execute('SELECT usuario_id FROM perfiles WHERE id = ?', (perfil_id,))
    perfil = cursor.fetchone()
    
    if perfil is None:
        flash('❌ Perfil no encontrado', 'danger')
        conn.close()
        return redirect(url_for('gestion_usuarios'))
    
    usuario_id = perfil[0]
    
    cursor.execute('DELETE FROM perfiles WHERE id = ?', (perfil_id,))
    
    conn.commit()
    conn.close()
    
    flash('🗑️ ¡Perfil eliminado correctamente!', 'danger')
    return redirect(url_for('admin_perfiles_usuario', usuario_id=usuario_id))



# Agrega esta ruta ANTES de if __name__ == '__main__':

@app.route('/debug-db')
def debug_db():
    """Ruta temporal para debug de base de datos"""
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    resultado = {}
    
    # Obtener todas las tablas
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tablas = [tabla[0] for tabla in cursor.fetchall()]
    
    for tabla in tablas:
        cursor.execute(f"SELECT * FROM {tabla}")
        resultado[tabla] = cursor.fetchall()
    
    conn.close()
    
    # Mostrar en formato legible
    debug_html = "<h1>Debug Base de Datos</h1>"
    for tabla, datos in resultado.items():
        debug_html += f"<h2>Tabla: {tabla}</h2>"
        debug_html += f"<p>Registros: {len(datos)}</p>"
        for registro in datos:
            debug_html += f"<pre>{registro}</pre>"
        debug_html += "<hr>"
    
    return debug_html


if __name__ == '__main__':
    print("🚀 Iniciando aplicación Flask...")
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)