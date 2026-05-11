from flask import Blueprint, redirect, render_template, request, url_for, flash
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import Person, User

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
@login_required
def dashboard():
    return render_template(
        "dashboard.html",
        total_users=User.query.count(),
        total_people=Person.query.count(),
    )


@main_bp.route("/profile", methods=["POST"])
@login_required
def profile_edit():
    new_name = request.form.get("name", current_user.name).strip()
    new_email = request.form.get("email", current_user.email).strip().lower()
    exists_email = User.query.filter(User.email == new_email, User.id != current_user.id).first()
    if exists_email:
        flash("Este e-mail já está em uso por outro usuário.", "danger")
        return redirect(request.referrer or url_for("main.dashboard"))

    current_user.name = new_name
    current_user.email = new_email
    pwd = request.form.get("password", "").strip()
    if pwd:
        current_user.set_password(pwd)
    try:
        db.session.commit()
        flash("Perfil atualizado com sucesso.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Este e-mail já está em uso por outro usuário.", "danger")
    return redirect(request.referrer or url_for("main.dashboard"))
