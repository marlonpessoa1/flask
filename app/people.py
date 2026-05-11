from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from .decorators import admin_required
from .extensions import db
from .models import Person

people_bp = Blueprint("people", __name__, url_prefix="/people")


@people_bp.route("")
@login_required
@admin_required
def list_people():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)

    query = Person.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Person.full_name.ilike(like),
                Person.address.ilike(like),
                Person.cep.ilike(like),
                Person.cpf.ilike(like),
                Person.rg.ilike(like),
            )
        )

    pagination = query.order_by(Person.id.desc()).paginate(page=page, per_page=8, error_out=False)
    return render_template("people.html", people=pagination.items, pagination=pagination, q=q)


@people_bp.route("/create", methods=["POST"])
@login_required
@admin_required
def create_person():
    try:
        db.session.rollback()

        full_name = request.form.get("full_name", "").strip()
        address = request.form.get("address", "").strip()
        cep = request.form.get("cep", "").strip()
        cpf = request.form.get("cpf", "").strip()
        rg = request.form.get("rg", "").strip()

        if Person.query.filter_by(cpf=cpf).first():
            flash("CPF já cadastrado para outra pessoa.", "danger")
            return redirect(url_for("people.list_people"))
        if Person.query.filter_by(rg=rg).first():
            flash("RG já cadastrado para outra pessoa.", "danger")
            return redirect(url_for("people.list_people"))

        person = Person(full_name=full_name, address=address, cep=cep, cpf=cpf, rg=rg)
        db.session.add(person)
        db.session.commit()
        flash("Pessoa cadastrada com sucesso.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("CPF ou RG já cadastrado para outra pessoa.", "danger")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Não foi possível cadastrar a pessoa. Tente novamente.", "danger")
    return redirect(url_for("people.list_people"))


@people_bp.route("/<int:person_id>/edit", methods=["POST"])
@login_required
@admin_required
def edit_person(person_id):
    person = Person.query.get_or_404(person_id)

    new_full_name = request.form.get("full_name", person.full_name).strip()
    new_address = request.form.get("address", person.address).strip()
    new_cep = request.form.get("cep", person.cep).strip()
    new_cpf = request.form.get("cpf", person.cpf).strip()
    new_rg = request.form.get("rg", person.rg).strip()

    exists_cpf = Person.query.filter(Person.cpf == new_cpf, Person.id != person.id).first()
    if exists_cpf:
        flash("CPF já cadastrado para outra pessoa.", "danger")
        return redirect(url_for("people.list_people"))

    exists_rg = Person.query.filter(Person.rg == new_rg, Person.id != person.id).first()
    if exists_rg:
        flash("RG já cadastrado para outra pessoa.", "danger")
        return redirect(url_for("people.list_people"))

    person.full_name = new_full_name
    person.address = new_address
    person.cep = new_cep
    person.cpf = new_cpf
    person.rg = new_rg
    try:
        db.session.commit()
        flash("Pessoa atualizada com sucesso.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("CPF ou RG já cadastrado para outra pessoa.", "danger")
    return redirect(url_for("people.list_people"))


@people_bp.route("/<int:person_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_person(person_id):
    person = Person.query.get_or_404(person_id)
    db.session.delete(person)
    db.session.commit()
    flash("Pessoa excluída com sucesso.", "success")
    return redirect(url_for("people.list_people"))
