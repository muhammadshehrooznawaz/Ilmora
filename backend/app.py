
from flask import Flask, render_template, abort
from jinja2 import TemplateNotFound

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/<page>")
def show_page(page):
    if not page.endswith(".html"):
        abort(404)

    try:
        return render_template(page)
    except TemplateNotFound:
        abort(404)


if __name__ == "__main__":
    app.run(debug=True)
