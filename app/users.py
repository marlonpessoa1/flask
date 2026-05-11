from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, current_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from .decorators import admin_required
from .extensions import db
from .models import User

users_bp = Blueprint("users", __name__, url_prefix="/users")


@users_bp.route("")
@login_required
@admin_required
def list_users():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)

    query = User.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                User.name.ilike(like),
                User.username.ilike(like),
                User.email.ilike(like),
            )
        )

    pagination = query.order_by(User.id.desc()).paginate(page=page, per_page=8, error_out=False)
    return render_template("users.html", users=pagination.items, pagination=pagination, q=q)


@users_bp.route("/create", methods=["POST"])
@login_required
@admin_required
def create_user():
    try:
        db.session.rollback()

        name = request.form.get("name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", "user")
        password = request.form.get("password", "123456")

        if User.query.filter_by(username=username).first():
            flash("Nome de usuário já cadastrado.", "danger")
            return redirect(url_for("users.list_users"))
        if User.query.filter_by(email=email).first():
            flash("E-mail já cadastrado.", "danger")
            return redirect(url_for("users.list_users"))

        user = User(name=name, username=username, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Usuário cadastrado com sucesso.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("E-mail ou nome de usuário já cadastrado.", "danger")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Não foi possível cadastrar o usuário. Tente novamente.", "danger")
    return redirect(url_for("users.list_users"))


@users_bp.route("/<int:user_id>/edit", methods=["POST"])
@login_required
@admin_required
def edit_user(user_id):
    user = User.query.get_or_404(user_id)
    new_name = request.form.get("name", user.name).strip()
    new_username = request.form.get("username", user.username).strip()
    new_email = request.form.get("email", user.email).strip().lower()
    new_role = request.form.get("role", user.role)

    exists_username = User.query.filter(User.username == new_username, User.id != user.id).first()
    if exists_username:
        flash("Nome de usuário já cadastrado para outro usuário.", "danger")
        return redirect(url_for("users.list_users"))
    exists_email = User.query.filter(User.email == new_email, User.id != user.id).first()
    if exists_email:
        flash("E-mail já cadastrado para outro usuário.", "danger")
        return redirect(url_for("users.list_users"))

    user.name = new_name
    user.username = new_username
    user.email = new_email
    user.role = new_role
    password = request.form.get("password", "").strip()
    if password:
        user.set_password(password)
    try:
        db.session.commit()
        flash("Usuário atualizado com sucesso.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("E-mail ou nome de usuário já cadastrado para outro usuário.", "danger")
    return redirect(url_for("users.list_users"))


@users_bp.route("/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("Você não pode excluir seu próprio usuário.", "danger")
        return redirect(url_for("users.list_users"))

    db.session.delete(user)
    db.session.commit()
    flash("Usuário excluído com sucesso.", "success")
    return redirect(url_for("users.list_users"))
