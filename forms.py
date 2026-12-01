
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Email, Length


# REGISTRATION FORM
class RegisterForm(FlaskForm):
    email = StringField(
        "Email",
        validators=[
            InputRequired(),
            Email(),
            Length(max=50)
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            InputRequired(),
            Length(min=8, max=128)
        ]
    )

    submit = SubmitField("Register")


# LOGIN FORM
class LoginForm(FlaskForm):
    email = StringField(
        "Email",
        description="Your school email address",
        validators=[InputRequired(), Email(), Length(max=50)]
    )

    password = PasswordField(
        "Password",
        validators=[
            InputRequired(),
            Length(max=128)
        ]
    )

    submit = SubmitField("Login")
