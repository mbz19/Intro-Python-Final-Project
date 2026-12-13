# in web_app/routes/admin_routes.py
@admin_routes.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        admin_key = os.getenv("ADMIN_KEY")
        if admin_key and request.form.get("admin_key") == admin_key:
            session["is_admin"] = True
            return redirect("/attendance")
        flash("Wrong admin key.", "danger")
    return render_template("admin_login.html")

# at the top of the /attendance route:
if not session.get("is_admin"):
    return redirect("/admin/login")