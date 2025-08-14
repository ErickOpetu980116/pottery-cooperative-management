from flask import Flask, render_template, request, redirect, url_for, flash
import json, os, re
from typing import Dict, Any

app = Flask(__name__)
app.secret_key = "supersecretkey"

MATERIALS_FILE = "materials.json"
MEMBERS_FILE = "members.json"

# -------------------------
# Data handling
# -------------------------
def load_data(filename: str) -> Dict[str, Any]:
    try:
        if not os.path.exists(filename):
            return {}
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            flash(f"Warning: {filename} format invalid. Starting fresh.", "warning")
            return {}
        return data
    except json.JSONDecodeError:
        flash(f"Error: {filename} is corrupted.", "danger")
        return {}
    except Exception as e:
        flash(f"Error loading {filename}: {e}", "danger")
        return {}

def save_data(filename: str, data: Dict[str, Any]) -> bool:
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        flash(f"Error saving {filename}: {e}", "danger")
        return False

materials = load_data(MATERIALS_FILE)
members = load_data(MEMBERS_FILE)

# -------------------------
# Validation helpers
# -------------------------
def validate_text(value: str) -> bool:
    """Allow letters, spaces, and dots for names."""
    return bool(re.fullmatch(r"[A-Za-z\s.]+", value.strip()))

def validate_alphanumeric(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9]+", value.strip()))

def validate_contact(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9\s@+_.-]+", value.strip()))

def validate_skill_level(skill: str) -> bool:
    return skill.lower() in ("beginner", "intermediate", "advanced")

# -------------------------
# Home
# -------------------------
@app.route("/")
def home():
    return render_template("index.html")

# -------------------------
# Materials
# -------------------------
@app.route("/materials", methods=["GET", "POST"])
def manage_materials():
    global materials
    if request.method == "POST":
        try:
            name = request.form.get("name", "").title()
            supplier = request.form.get("supplier", "")
            quantity_str = request.form.get("quantity", "0")
            cost_str = request.form.get("cost", "0.0")

            if not name or not validate_text(name):
                raise ValueError("Material name can only contain letters, spaces, and dots.")
            if not supplier or not validate_text(supplier):
                raise ValueError("Supplier name can only contain letters, spaces, and dots.")

            try:
                quantity = int(quantity_str)
            except ValueError:
                raise ValueError("Quantity must be an integer.")

            try:
                cost = float(cost_str)
            except ValueError:
                raise ValueError("Cost must be a number.")

            if quantity < 0 or cost < 0:
                raise ValueError("Quantity and cost must be non-negative.")

            materials[name] = {
                "supplier": supplier,
                "quantity": quantity,
                "cost_per_unit": cost
            }
            if save_data(MATERIALS_FILE, materials):
                flash(f"Material '{name}' added successfully.", "success")

        except ValueError as ve:
            flash(str(ve), "danger")
        except Exception as e:
            flash(f"Error adding material: {e}", "danger")

        return redirect(url_for("manage_materials"))

    # GET (search)
    query = request.args.get("search", "").strip().lower()
    if "search" in request.args and not query:
        flash("Please enter something to search.", "warning")
        return redirect(url_for("manage_materials"))
    filtered = {k: v for k, v in materials.items() if query in k.lower()} if query else materials
    return render_template("materials.html", materials=filtered, search=request.args.get("search", ""))

@app.route("/materials/update/<name>", methods=["POST"])
def update_material(name):
    try:
        if name not in materials:
            flash(f"Material '{name}' not found.", "danger")
            return redirect(url_for("manage_materials"))

        try:
            change = int(request.form.get("change", "0"))
        except ValueError:
            raise ValueError("Quantity change must be an integer.")

        new_qty = materials[name]["quantity"] + change
        if new_qty < 0:
            raise ValueError("Resulting quantity cannot be negative.")

        materials[name]["quantity"] = new_qty
        if save_data(MATERIALS_FILE, materials):
            flash(f"Quantity for '{name}' updated to {new_qty}.", "success")

    except ValueError as ve:
        flash(str(ve), "danger")
    except Exception as e:
        flash(f"Error updating material: {e}", "danger")

    return redirect(url_for("manage_materials"))

@app.route("/materials/delete/<name>", methods=["POST"])
def delete_material(name):
    try:
        if name not in materials:
            flash(f"Material '{name}' not found.", "danger")
        else:
            del materials[name]
            if save_data(MATERIALS_FILE, materials):
                flash(f"Material '{name}' deleted successfully.", "success")
    except Exception as e:
        flash(f"Error deleting material: {e}", "danger")

    return redirect(url_for("manage_materials"))

# -------------------------
# Members
# -------------------------
@app.route("/members", methods=["GET", "POST"])
def manage_members():
    global members
    if request.method == "POST":
        try:
            member_id = request.form.get("member_id", "")
            name = request.form.get("name", "").title()
            contact = request.form.get("contact", "")
            address = request.form.get("address", "")
            skill = request.form.get("skill", "beginner").lower()

            if not member_id or not validate_alphanumeric(member_id):
                raise ValueError("Member ID can only contain letters and numbers (no spaces).")
            if member_id in members:
                raise ValueError("Member ID already exists.")
            if not name or not validate_text(name):
                raise ValueError("Member name can only contain letters, spaces, and dots.")
            if contact and not validate_contact(contact):
                raise ValueError("Contact contains invalid characters.")
            if address and not validate_text(address):
                raise ValueError("Address can only contain letters, spaces, and dots.")
            if not validate_skill_level(skill):
                raise ValueError("Skill must be beginner, intermediate, or advanced.")

            members[member_id] = {
                "name": name,
                "contact": contact,
                "address": address,
                "skill_level": skill
            }
            if save_data(MEMBERS_FILE, members):
                flash(f"Member '{name}' (ID: {member_id}) added successfully.", "success")

        except ValueError as ve:
            flash(str(ve), "danger")
        except Exception as e:
            flash(f"Error adding member: {e}", "danger")

        return redirect(url_for("manage_members"))

    # GET (search)
    query = request.args.get("search", "").strip().lower()
    if "search" in request.args and not query:
        flash("Please enter something to search.", "warning")
        return redirect(url_for("manage_members"))
    filtered = {k: v for k, v in members.items() if query in k.lower() or query in v["name"].lower()} if query else members
    return render_template("members.html", members=filtered, search=request.args.get("search", ""))

@app.route("/members/delete/<member_id>", methods=["POST"])
def delete_member(member_id):
    try:
        if member_id not in members:
            flash(f"Member with ID '{member_id}' not found.", "danger")
        else:
            deleted_name = members[member_id]["name"]
            del members[member_id]
            if save_data(MEMBERS_FILE, members):
                flash(f"Member '{deleted_name}' deleted successfully.", "success")
    except Exception as e:
        flash(f"Error deleting member: {e}", "danger")

    return redirect(url_for("manage_members"))

# -------------------------
# Error handlers
# -------------------------
@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404

@app.errorhandler(500)
def internal_error(e):
    return render_template("500.html"), 500

# -------------------------
# Run app
# -------------------------
if __name__ == "__main__":
    if not os.path.exists(MATERIALS_FILE):
        save_data(MATERIALS_FILE, {})
    if not os.path.exists(MEMBERS_FILE):
        save_data(MEMBERS_FILE, {})
    app.run(debug=True)
