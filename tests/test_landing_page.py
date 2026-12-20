from pathlib import Path
import ast


ROOT = Path(__file__).resolve().parents[1]


def test_public_homepage_route_serves_the_static_landing_page():
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    route = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "homepage"
    )
    has_home_route = any(
        isinstance(item, ast.Call)
        and isinstance(item.func, ast.Attribute)
        and ast.unparse(item.func) == "app.get"
        and item.args
        and isinstance(item.args[0], ast.Constant)
        and item.args[0].value == "/"
        for item in route.decorator_list
    )
    serves_landing_page = any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "send_static_file"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value == "index.html"
        for node in ast.walk(route)
    )
    assert has_home_route
    assert serves_landing_page


def test_landing_page_has_persian_rtl_space_theme_and_safe_product_claims():
    page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    assert '<html lang="fa" dir="rtl">' in page
    assert "Global Post Engine" in page
    assert "Draft" in page
    assert "radial-gradient" in page
    assert "prefers-reduced-motion" in page
    assert "آداپتورهای رسمی شبکه‌های ایرانی هنوز فعال نیستند" in page


def test_health_endpoint_route_is_preserved():
    app_source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert '@app.get("/health")' in app_source
