from flask import Flask, render_template, redirect, url_for, flash, request
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
from datetime import date, datetime
import os
from dotenv import load_dotenv

# ===== PARCHE PARA WERKZEUG (SOLUCIONA ERROR DE IMPORTACIÓN) =====
import werkzeug.urls
if not hasattr(werkzeug.urls, 'url_decode'):
    werkzeug.urls.url_decode = werkzeug.urls.url_unquote_plus
# ===== FIN PARCHE =====

load_dotenv()

# Inicializar extensión
from extensions import db, login_manager

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'tu-clave-secreta-aqui')

# ===== CONFIGURACIÓN PARA POSTGRESQL (OPTIMIZADA PARA RENDER) =====
DATABASE_URL = os.getenv('DATABASE_URL')

if DATABASE_URL:
    app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
    print("✅ Conectando a PostgreSQL en:", DATABASE_URL)
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventario.db'
    print("⚠️ Usando SQLite (no se encontró DATABASE_URL)")

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ===== CONFIGURACIÓN DEL POOL DE CONEXIONES (OPTIMIZADA PARA RENDER) =====
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_size': 20,              # Conexiones permanentes (aumentado)
    'max_overflow': 40,           # Conexiones adicionales si hay demanda (aumentado)
    'pool_recycle': 300,          # Reciclar conexiones cada 5 minutos
    'pool_pre_ping': True,        # Verificar conexión antes de usarla
    'pool_timeout': 60,           # Tiempo máximo de espera para conexión (aumentado)
    'echo_pool': False,           # Desactivar logs del pool para mejor rendimiento
}

# Inicializar db con app
db.init_app(app)
login_manager.init_app(app)

# Importar modelos después de inicializar db
from models import User, Equipo

# ===== LIBERAR CONEXIONES AL FINAL DE CADA PETICIÓN =====
@app.teardown_appcontext
def shutdown_session(exception=None):
    """Asegura que las conexiones se liberen correctamente"""
    db.session.remove()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ==================== RUTAS ====================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash('¡Bienvenido! Has iniciado sesión correctamente.', 'success')
            return redirect(url_for('inventario'))
        else:
            flash('Usuario o contraseña incorrectos', 'danger')
    
    return render_template('login.html')

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Las contraseñas no coinciden', 'danger')
            return render_template('registro.html')
        
        if User.query.filter_by(username=username).first():
            flash('El nombre de usuario ya está registrado', 'danger')
            return render_template('registro.html')
        
        if User.query.filter_by(email=email).first():
            flash('El correo electrónico ya está registrado', 'danger')
            return render_template('registro.html')
        
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, email=email, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registro exitoso. Por favor inicia sesión.', 'success')
        return redirect(url_for('login'))
    
    return render_template('registro.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Has cerrado sesión correctamente.', 'info')
    return redirect(url_for('index'))

@app.route('/inventario')
@login_required
def inventario():
    equipos = Equipo.query.all()
    return render_template('inventario.html', equipos=equipos)

# ==================== FUNCIÓN PARA CONVERTIR FECHAS ====================

def convertir_fecha(fecha_str):
    """Convierte string de fecha a objeto date o None"""
    if not fecha_str or fecha_str == '':
        return None
    try:
        return datetime.strptime(fecha_str, '%Y-%m-%d').date()
    except ValueError:
        return None

# ==================== AGREGAR EQUIPO ====================

@app.route('/agregar_equipo', methods=['GET', 'POST'])
@login_required
def agregar_equipo():
    if request.method == 'POST':
        try:
            nombre = request.form.get('nombre', '').strip()
            codigo = request.form.get('codigo', '').strip()
            
            if not nombre or not codigo:
                flash('El nombre y código son obligatorios', 'danger')
                return render_template('agregar_equipo.html')
            
            if Equipo.query.filter_by(codigo=codigo).first():
                flash('El código ya está registrado. Use un código diferente.', 'danger')
                return render_template('agregar_equipo.html')
            
            # CONVERTIR FECHAS CORRECTAMENTE
            fecha_adquisicion = convertir_fecha(request.form.get('fecha_adquisicion'))
            ultimo_mantenimiento = convertir_fecha(request.form.get('ultimo_mantenimiento'))
            garantia = convertir_fecha(request.form.get('garantia'))
            
            nuevo_equipo = Equipo(
                nombre=nombre,
                codigo=codigo,
                estado=request.form.get('estado', 'Operativo'),
                ubicacion=request.form.get('ubicacion', '').strip(),
                fecha_adquisicion=fecha_adquisicion,
                ultimo_mantenimiento=ultimo_mantenimiento,
                garantia=garantia,
                proveedor=request.form.get('proveedor', '').strip(),
                observaciones=request.form.get('observaciones', '').strip()
            )
            
            db.session.add(nuevo_equipo)
            db.session.commit()
            flash('✅ Equipo agregado exitosamente', 'success')
            return redirect(url_for('inventario'))
            
        except Exception as e:
            db.session.rollback()
            print(f"Error: {e}")
            flash(f'❌ Error al agregar el equipo: {str(e)}', 'danger')
            return render_template('agregar_equipo.html')
        finally:
            db.session.remove()  # Liberar conexión
    
    return render_template('agregar_equipo.html')

# ==================== EDITAR EQUIPO ====================

@app.route('/editar_equipo/<int:id>', methods=['GET', 'POST'])
@login_required
def editar_equipo(id):
    equipo = Equipo.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            nombre = request.form.get('nombre', '').strip()
            codigo = request.form.get('codigo', '').strip()
            
            if not nombre or not codigo:
                flash('El nombre y código son obligatorios', 'danger')
                return render_template('editar_equipo.html', equipo=equipo)
            
            # Verificar código duplicado (excluyendo el equipo actual)
            codigo_existente = Equipo.query.filter(Equipo.codigo == codigo, Equipo.id != id).first()
            if codigo_existente:
                flash('El código ya está registrado por otro equipo.', 'danger')
                return render_template('editar_equipo.html', equipo=equipo)
            
            # CONVERTIR FECHAS CORRECTAMENTE
            fecha_adquisicion = convertir_fecha(request.form.get('fecha_adquisicion'))
            ultimo_mantenimiento = convertir_fecha(request.form.get('ultimo_mantenimiento'))
            garantia = convertir_fecha(request.form.get('garantia'))
            
            equipo.nombre = nombre
            equipo.codigo = codigo
            equipo.estado = request.form.get('estado', 'Operativo')
            equipo.ubicacion = request.form.get('ubicacion', '').strip()
            equipo.fecha_adquisicion = fecha_adquisicion
            equipo.ultimo_mantenimiento = ultimo_mantenimiento
            equipo.garantia = garantia
            equipo.proveedor = request.form.get('proveedor', '').strip()
            equipo.observaciones = request.form.get('observaciones', '').strip()
            
            db.session.commit()
            flash('✅ Equipo actualizado exitosamente', 'success')
            return redirect(url_for('inventario'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'❌ Error al actualizar el equipo: {str(e)}', 'danger')
            return render_template('editar_equipo.html', equipo=equipo)
        finally:
            db.session.remove()  # Liberar conexión
    
    return render_template('editar_equipo.html', equipo=equipo)

@app.route('/eliminar_equipo/<int:id>')
@login_required
def eliminar_equipo(id):
    try:
        equipo = Equipo.query.get_or_404(id)
        db.session.delete(equipo)
        db.session.commit()
        flash('✅ Equipo eliminado exitosamente', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'❌ Error al eliminar el equipo: {str(e)}', 'danger')
    finally:
        db.session.remove()  # Liberar conexión
    
    return redirect(url_for('inventario'))

# ==================== CONTEXT PROCESSOR ====================

@app.context_processor
def utility_processor():
    return dict(today=date.today())

# ==================== VERIFICAR CONEXIÓN A POSTGRESQL ====================

def test_db_connection():
    """Prueba la conexión a la base de datos"""
    try:
        from sqlalchemy import text
        db.session.execute(text('SELECT 1'))
        print("✅ Conexión a PostgreSQL establecida correctamente")
        return True
    except Exception as e:
        print(f"❌ Error al conectar a PostgreSQL: {e}")
        return False

# ==================== CREAR BASE DE DATOS ====================

with app.app_context():
    # Verificar conexión
    test_db_connection()
    
    # Crear tablas
    db.create_all()
    print("✅ Tablas creadas/verificadas")
    
    # Crear usuario admin por defecto
    if not User.query.filter_by(username='admin').first():
        admin_user = User(
            username='admin',
            email='admin@cns.gob.bo',
            password=generate_password_hash('admin123')
        )
        db.session.add(admin_user)
        db.session.commit()
        print("=" * 50)
        print("✅ Usuario admin creado:")
        print("   Usuario: admin")
        print("   Contraseña: admin123")
        print("=" * 50)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)