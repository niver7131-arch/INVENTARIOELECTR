from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, DateField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, EqualTo

class LoginForm(FlaskForm):
    username = StringField('Usuario', validators=[DataRequired()])
    password = PasswordField('Contraseña', validators=[DataRequired()])
    submit = SubmitField('Iniciar Sesión')

class RegistroForm(FlaskForm):
    username = StringField('Usuario', validators=[DataRequired(), Length(min=4, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Contraseña', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirmar Contraseña', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Registrarse')

class EquipoForm(FlaskForm):
    nombre = StringField('Nombre del Equipo', validators=[DataRequired()])
    codigo = StringField('Código', validators=[DataRequired()])
    estado = SelectField('Estado', choices=[
        ('Operativo', 'Operativo'),
        ('En Reparación', 'En Reparación'),
        ('En Mantenimiento', 'En Mantenimiento'),
        ('Fuera de Servicio', 'Fuera de Servicio')
    ])
    ubicacion = StringField('Ubicación')
    fecha_adquisicion = DateField('Fecha de Adquisición', format='%Y-%m-%d')
    ultimo_mantenimiento = DateField('Último Mantenimiento', format='%Y-%m-%d')
    garantia = DateField('Garantía', format='%Y-%m-%d')
    proveedor = StringField('Proveedor')
    observaciones = TextAreaField('Observaciones')
    submit = SubmitField('Guardar Equipo')