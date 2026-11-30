# -*- coding: utf-8 -*-
"""
学情罗盘 · 项目源码合集（单文件）
============================================================
生成方式：从 学情罗盘-离线注释版.zip 中抽取项目自身源码，按目录顺序拼接。
收录范围：桌面端 app 目录 与 手机端 src/main/python 目录，共 41 个 .py，约 12232 行。
不含：runtime（Python 运行时）、mysql（数据库服务）、build（编译产物）、模板与静态资源。

说明：
1. 这不是可直接运行的程序，是方便提交、传阅、通读的源码合集。
2. 要恢复成原始目录，按每个分段的 "# 文件 NN：路径" 标题拆回对应位置即可。
3. 手机端 luopan 与桌面端 app 大部分文件相同；不同处主要是 config.py（连接方式）
   以及手机端多出的 pymysql 兼容层、sync_client.py、mobile_server.py。
"""

# ============================================================
# 目录
# ============================================================
#  1. [app] app.py  (175 行)
#  2. [app] auth.py  (128 行)
#  3. [app] blueprints\__init__.py  (18 行)
#  4. [app] blueprints\admin.py  (711 行)
#  5. [app] blueprints\auth_routes.py  (172 行)
#  6. [app] blueprints\student.py  (349 行)
#  7. [app] blueprints\sync_api.py  (60 行)
#  8. [app] blueprints\teacher.py  (1301 行)
#  9. [app] comment_ai.py  (683 行)
# 10. [app] config.py  (73 行)
# 11. [app] db.py  (96 行)
# 12. [app] excel_io.py  (387 行)
# 13. [app] init_db.py  (99 行)
# 14. [app] run.py  (63 行)
# 15. [app] seed.py  (427 行)
# 16. [app] services.py  (957 行)
# 17. [app] sync_merge.py  (279 行)
# 18. [app] tools\ensure_db.py  (67 行)
# 19. [app] tools\mock_llm_server.py  (61 行)
# 20. [app] tools\start_mysql.py  (180 行)
# 21. [app] tools\stop_mysql.py  (71 行)
# 22. [mobile] luopan\app.py  (175 行)
# 23. [mobile] luopan\auth.py  (128 行)
# 24. [mobile] luopan\blueprints\__init__.py  (18 行)
# 25. [mobile] luopan\blueprints\admin.py  (711 行)
# 26. [mobile] luopan\blueprints\auth_routes.py  (172 行)
# 27. [mobile] luopan\blueprints\student.py  (349 行)
# 28. [mobile] luopan\blueprints\sync_api.py  (60 行)
# 29. [mobile] luopan\blueprints\teacher.py  (1301 行)
# 30. [mobile] luopan\comment_ai.py  (683 行)
# 31. [mobile] luopan\config.py  (74 行)
# 32. [mobile] luopan\db.py  (96 行)
# 33. [mobile] luopan\excel_io.py  (387 行)
# 34. [mobile] luopan\pymysql\__init__.py  (87 行)
# 35. [mobile] luopan\pymysql\connections.py  (9 行)
# 36. [mobile] luopan\pymysql\cursors.py  (88 行)
# 37. [mobile] luopan\pymysql\err.py  (40 行)
# 38. [mobile] luopan\services.py  (957 行)
# 39. [mobile] luopan\sync_client.py  (186 行)
# 40. [mobile] luopan\sync_merge.py  (279 行)
# 41. [mobile] mobile_server.py  (75 行)

#====================================================================
# 文件 01：app.py
# 位置：学情罗盘-离线注释版\app\app.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是网站的“总装车间”。它创建网站对象、加载配置、连接数据库、
# 把四个分区（登录/管理员/老师/学生）挂上去、定义首页跳转、
# 定义页面上数字的显示格式、以及各种出错页面。
# 别的文件导入本文件时，就会得到一个已经装好的网站 app。
# ============================================================

import secrets                          # secrets：生成随机密钥
from datetime import date, datetime     # date/datetime：处理日期时间
from pathlib import Path                # Path：方便地拼出文件路径

from flask import Flask, g, redirect, render_template, url_for
# Flask：创建网站；g：请求储物盒；redirect：跳转；render_template：渲染模板；url_for：生成网址

import auth                             # 导入登录权限模块
from blueprints.admin import bp as admin_bp          # 管理员分区
from blueprints.auth_routes import bp as auth_bp     # 登录分区
from blueprints.student import bp as student_bp      # 学生分区
from blueprints.sync_api import syncapi                # 局域网同步接口
from blueprints.teacher import bp as teacher_bp      # 老师分区
from config import Config               # 导入配置表
from db import init_app as init_db     # 导入“注册数据库收尾”的函数

APP_TITLE = "学情罗盘-学生成绩管理系统"   # 网站标题，所有页面共用


def _ensure_secret_key(app):
    """确保网站有一个会话加密密钥：优先用配置里的，没有就从本地文件读，
    再没有就新造一个随机密钥并存盘（保证重启后登录状态不失效）。"""
    if app.config.get("SECRET_KEY"):   # 配置里已有密钥，直接用
        return
    key_path = Path(app.instance_path) / "secret_key"   # 密钥文件路径
    if key_path.exists():              # 本地已有密钥文件，读出来用
        app.config["SECRET_KEY"] = key_path.read_text(encoding="utf-8").strip()
    else:
        key = secrets.token_hex(32)    # 新造一个 64 位随机密钥
        key_path.write_text(key, encoding="utf-8")   # 存到本地文件
        app.config["SECRET_KEY"] = key


def create_app(test_config=None):
    """创建并装好一个网站对象（工厂函数）。test_config 是测试时可临时覆盖的配置。"""
    # 创建 Flask 网站，instance 目录相对本文件
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)     # 把配置表加载进网站
    if test_config:                   # 有测试配置就覆盖上去
        app.config.update(test_config)

    # 确保 instance 目录和上传目录存在（不存在就创建）
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    _ensure_secret_key(app)           # 准备会话密钥

    init_db(app)                      # 注册“请求结束自动关数据库连接”
    auth.init_app(app)                # 注册登录加载、防伪造检查等

    # 把各个分区挂到网站上，用户访问对应网址时由它们处理
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(student_bp)
    # 局域网自动同步的对端接口（手机连同一 WiFi 时直接调 /sync-api/*）
    app.register_blueprint(syncapi)

    @app.route("/")                   # 根路径“/”：打开网站首页时
    def index():
        if g.user:    # 已登录：按角色跳到各自的首页
            return redirect(url_for(f"{g.user['role']}.dashboard"))
        return redirect(url_for("auth.login"))   # 没登录：跳到登录页

    # ---- 下面是几个“模板过滤器”：网页模板显示数字前先按这里的格式处理 ----

    @app.template_filter("score")
    def score_filter(value):
        """成绩显示成一位小数（如 85.5）；空值显示短横。"""
        if value is None or value == "":
            return "—"
        try:
            return f"{float(value):.1f}"
        except (TypeError, ValueError):   # 转不成数字就原样返回
            return value

    @app.template_filter("pct")
    def pct_filter(value):
        """百分比显示（如 85.5%）；空值显示短横。"""
        if value is None or value == "":
            return "—"
        try:
            return f"{float(value):.1f}%"
        except (TypeError, ValueError):
            return value

    @app.template_filter("num")
    def num_filter(value):
        """普通数字显示，去掉多余的小数点尾巴；空值显示短横。"""
        if value is None or value == "":
            return "—"
        try:
            number = float(value)
        except (TypeError, ValueError):
            return value
        return f"{number:g}"

    @app.template_filter("rate")
    def rate_filter(score, full_score):
        """得分率（百分比）：得分 ÷ 满分 ×100，保留一位小数。
        单独写在这里，是为了避免模板里小数（Decimal）和浮点数混算出错。"""
        if score is None or not full_score:
            return None
        try:
            return round(float(score) / float(full_score) * 100, 1)
        except (TypeError, ValueError, ZeroDivisionError):
            return None

    @app.template_filter("date_cn")
    def date_cn_filter(value):
        """日期格式化成 年-月-日（如 2026-09-25）。"""
        if isinstance(value, (date, datetime)):
            return value.strftime("%Y-%m-%d")
        return value or ""

    @app.template_filter("datetime_cn")
    def datetime_cn_filter(value):
        """日期时间格式化成 年-月-日 时:分（如 2026-09-25 14:30）。"""
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M")
        return date_cn_filter(value)

    @app.context_processor
    def inject_globals():
        """把“当前登录用户”和“网站标题”自动塞给所有页面模板，
        这样每个页面都能直接用 current_user、app_title。"""
        return {
            "current_user": g.get("user"),
            "app_title": APP_TITLE,
        }

    def render_error(code, message):
        """统一渲染出错页面：把错误码和提示文字交给错误模板。"""
        return render_template("errors/error.html", code=code, message=message), code

    # ---- 下面是各种 HTTP 错误码的处理页面 ----
    @app.errorhandler(400)
    def handle_400(error):
        return render_error(400, getattr(error, "description", "请求无效"))

    @app.errorhandler(403)
    def handle_403(error):
        return render_error(403, getattr(error, "description", "没有访问权限"))

    @app.errorhandler(404)
    def handle_404(error):
        return render_error(404, "页面不存在或数据已被删除")

    @app.errorhandler(413)
    def handle_413(error):
        return render_error(413, "上传文件过大，请控制在 8MB 以内")

    @app.errorhandler(500)
    def handle_500(error):
        app.logger.exception("服务器内部错误")   # 把错误记进日志，方便排查
        return render_error(500, "服务器开小差了，请稍后重试或联系管理员")

    return app   # 返回装好的网站对象


# 模块被导入时就创建好网站对象，供 run.py 使用
app = create_app()


if __name__ == "__main__":
    # 直接运行本文件时启动（一般由 run.py 统一启动，这里是备用）
    app.run(host="127.0.0.1", port=5000, debug=True)

#====================================================================
# 文件 02：auth.py
# 位置：学情罗盘-离线注释版\app\auth.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“登录与权限管家”。负责：判断当前是谁登录了、这个账号是什么角色、
# 有没有资格访问某个页面、登录密码校验、修改密码、以及表单防伪造（CSRF）。
# ============================================================

import hmac                       # hmac：安全比较工具，用来逐字符比对两个令牌（防止计时泄露）
import secrets                    # secrets：生成随机数工具，用来造防伪造令牌
from functools import wraps       # wraps：保留被装饰函数的原名，不影响路由识别

from flask import abort, flash, g, redirect, request, session, url_for
# abort：直接返回错误状态码；flash：在页面弹提示；g：请求临时储物盒；
# redirect：跳转到别的页面；request：读取浏览器发来的请求；
# session：保存登录状态的小本子；url_for：按路由名生成网址
from werkzeug.security import check_password_hash, generate_password_hash
# check_password_hash：比对密码哈希；generate_password_hash：给密码加密成哈希

from db import query_one          # 从 db.py 导入“查一条记录”的函数


def load_logged_in_user() -> None:
    """每次请求前自动执行：从登录小本子里取出用户编号，去数据库把这个用户的信息查出来，
    放进 g.user，供后面的页面使用。查不到或账号被停用就清空登录状态。"""
    if request.endpoint == "static":   # 访问静态资源（图片、CSS、JS）时不用查，直接跳过
        return
    user_id = session.get("user_id")   # 从登录小本子里拿当前用户编号
    g.user = None                      # 先默认“没登录”
    if not user_id:                    # 小本子里没有编号，说明没登录，直接返回
        return
    # 去 users 表查这个用户：基本信息，以及他是不是某班的班主任（带出所带班级名）
    user = query_one(
        """SELECT u.id, u.username, u.real_name, u.role, u.is_active,
                  (SELECT c.name FROM classes c WHERE c.head_teacher_id = u.id) AS head_class
           FROM users u WHERE u.id = %s""",
        (user_id,),
    )
    if user and user["is_active"]:      # 查到了，且账号是启用状态
        g.user = user                  # 把用户信息存进储物盒，页面就能用了
    else:
        session.clear()                # 查不到或被停用：清空登录状态，相当于强制下线


def csrf_token() -> str:
    """生成/取回一个防伪造令牌（CSRF token），每个浏览器登录后有自己的一份。"""
    token = session.get("_csrf_token")
    if not token:                       # 小本子里还没有，就新造一个随机令牌
        token = secrets.token_hex(16)
        session["_csrf_token"] = token
    return token


def csrf_protect() -> None:
    """每次收到表单提交（POST）时自动检查：表单里带的令牌必须和自己小本子里的一致，
    不一致就拒绝（防止别人伪造一个假表单来提交）。"""
    if request.method != "POST":       # 只有提交表单才检查，打开页面（GET）不查
        return
    # 局域网同步接口例外：它不带浏览器会话，改用「同步口令」校验（见 blueprints/sync_api.py）
    if request.blueprint == "syncapi":
        return
    # 从表单或请求头里取出对方带来的令牌
    sent = request.form.get("_csrf_token") or request.headers.get("X-CSRF-Token", "")
    expected = session.get("_csrf_token", "")      # 自己小本子里应有的令牌
    # 两边都要有，且用安全方式逐字符比对一致；否则判定为伪造，返回 400 错误
    if not expected or not sent or not hmac.compare_digest(sent, expected):
        abort(400, description="表单已过期或来源校验失败，请刷新页面后重试。")


def init_app(app) -> None:
    """把上面几个“每次请求前后自动执行”的函数注册给网站。"""
    app.before_request(load_logged_in_user)   # 请求进来先加载当前用户
    app.before_request(csrf_protect)         # 再做表单防伪造检查
    app.jinja_env.globals["csrf_token"] = csrf_token  # 让网页模板里能直接调用 csrf_token()


def login_required(view):
    """装饰器：给某个页面加“必须登录才能看”的门槛。没登录就跳到登录页。"""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:   # 没登录
            # 跳到登录页，并把当前要去的地址带过去，登录成功后再跳回来
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)   # 已登录，正常执行原页面函数
    return wrapped


def role_required(*roles):
    """装饰器：给页面加“指定角色才能看”的门槛（比如只有管理员能进）。

    用法：@role_required("admin")，括号里可写多个允许的角色。
    """
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:   # 没登录：先去登录
                return redirect(url_for("auth.login", next=request.full_path))
            # 登录了但角色不在允许名单里：返回 403 无权访问
            if g.user["role"] not in roles:
                abort(403, description="当前账号无权访问该页面。")
            return view(*args, **kwargs)
        return wrapped
    return decorator


def verify_password(user_id: int, password: str) -> bool:
    """校验某个用户输入的密码对不对：从库里取出加密哈希，和输入密码比对。"""
    row = query_one("SELECT password_hash FROM users WHERE id = %s", (user_id,))
    # 查到记录且哈希比对通过就返回 True
    return bool(row and check_password_hash(row["password_hash"], password))


def update_password(user_id: int, new_password: str) -> None:
    """给指定用户设置新密码：先把新密码加密成哈希，再写回数据库。"""
    from db import execute   # 延迟导入，避免循环引用
    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (generate_password_hash(new_password), user_id),
    )


def flash_error(message: str) -> None:
    """在页面上弹一条红色错误提示。"""
    flash(message, "danger")


def flash_success(message: str) -> None:
    """在页面上弹一条绿色成功提示。"""
    flash(message, "success")

#====================================================================
# 文件 03：blueprints\__init__.py
# 位置：学情罗盘-离线注释版\app\blueprints\__init__.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这里定义了网站的“四个分区（蓝图）”。蓝图可以理解成把不同角色的页面
# 分到不同文件夹里管理：登录区、管理员区、老师区、学生区。
# 每个蓝图前面还带一段网址前缀，比如 /admin 开头就是管理员区。
# ============================================================

from flask import Blueprint   # Blueprint：Flask 的“分区”工具，用来把一组页面归到一起

# 登录区：网址不带前缀（/login、/logout、/password）
auth_bp = Blueprint("auth", __name__)
# 管理员区：所有网址都以 /admin 开头
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
# 老师区：所有网址都以 /teacher 开头
teacher_bp = Blueprint("teacher", __name__, url_prefix="/teacher")
# 学生区：所有网址都以 /student 开头
student_bp = Blueprint("student", __name__, url_prefix="/student")

#====================================================================
# 文件 04：blueprints\admin.py
# 位置：学情罗盘-离线注释版\app\blueprints\admin.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“教务管理员端”的路由文件。管理员在这里管理班级、教师、学生、
# 考试等基础档案：新增、编辑、删除、重置密码、批量导入。
# 每个 @bp.route 对应一个网址，函数名就是这个网址要做的事。
# ============================================================
"""管理员（教务）端：班级、教师、学生、考试管理。"""
import re
from datetime import datetime

import pymysql
from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.security import generate_password_hash

from db import execute, query_all, query_one, transaction
from services import (
    admin_counts,
    get_class,
    get_subjects,
    get_teacher,
    get_teacher_assignments,
    list_classes,
    list_exams_with_counts,
    list_majors,
    list_students,
    list_teachers,
)

bp = Blueprint("admin", __name__, url_prefix="/admin")

DEFAULT_PASSWORD = "123456"
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")


@bp.before_request
def require_admin():
    """访问管理员页面前先校验：未登录跳登录页，非管理员账号拒绝访问。"""
    if g.user is None:
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] != "admin":
        abort(403, description="只有教务管理员可以访问该页面。")


def _recent_imports(limit=6):
    """取最近若干条成绩导入记录，供首页展示。"""
    return query_all(
        """SELECT il.*, e.name AS exam_name, c.name AS class_name,
                  s.name AS subject_name, u.real_name AS teacher_name
           FROM import_logs il
           JOIN exams e ON e.id = il.exam_id
           JOIN classes c ON c.id = il.class_id
           LEFT JOIN subjects s ON s.id = il.subject_id
           JOIN users u ON u.id = il.teacher_id
           ORDER BY il.created_at DESC, il.id DESC
           LIMIT %s""",
        (limit,),
    )


@bp.route("/")
def dashboard():
    """教务管理员首页：各类账号/考试/成绩数量概览与最近动态。"""
    return render_template(
        "admin/dashboard.html",
        counts=admin_counts(),
        exams=list_exams_with_counts()[:4],
        classes=list_classes(),
        imports=_recent_imports(),
    )


# --------------------------------------------------------------------------
# 班级
# --------------------------------------------------------------------------
@bp.route("/classes")
def classes():
    """班级管理列表：查看、新增、编辑、删除班级。"""
    return render_template("admin/classes.html", classes=list_classes(), teachers=list_teachers())


def _class_form_values():
    """读取并整理班级新增/编辑表单提交的各项值。"""
    return {
        "name": request.form.get("name", "").strip(),
        "grade": request.form.get("grade", "").strip(),
        "major": request.form.get("major", "").strip(),
        "head_teacher_id": request.form.get("head_teacher_id", "").strip(),
        "allow_student_view": 1 if request.form.get("allow_student_view") else 0,
    }


def _validate_class(values, class_id=None):
    """校验班级表单是否合法（名称、专业、年级等），返回错误提示。"""
    errors = []
    if not values["name"]:
        errors.append("班级名称不能为空")
    elif len(values["name"]) > 80:
        errors.append("班级名称不能超过 80 个字符")

    if not values["major"]:
        errors.append("专业不能为空；专业用于阶段排名与专业平均分统计")
    elif len(values["major"]) > 50:
        errors.append("专业名称不能超过 50 个字符")

    if not values["grade"]:
        errors.append("年级不能为空；年级用于区分不同年级的专业阶段")

    head_id = values["head_teacher_id"] or None
    if head_id:
        try:
            head_id = int(head_id)
        except ValueError:
            errors.append("班主任选择无效")
            head_id = None
    values["head_teacher_id"] = head_id

    if head_id:
        if not get_teacher(head_id):
            errors.append("所选班主任不存在")
        else:
            conflict = query_one(
                "SELECT name FROM classes WHERE head_teacher_id = %s AND id <> %s",
                (head_id, class_id or 0),
            )
            if conflict:
                errors.append(f"该教师已经是“{conflict['name']}”的班主任，一个教师只能担任一个班的班主任")

    duplicate = query_one(
        "SELECT id FROM classes WHERE name = %s AND id <> %s",
        (values["name"], class_id or 0),
    )
    if duplicate:
        errors.append("班级名称已存在")
    return errors


@bp.route("/classes/new", methods=["GET", "POST"])
def class_new():
    """新增一个班级（GET 显示表单，POST 保存）。"""
    values = {"name": "", "grade": "", "major": "", "head_teacher_id": "", "allow_student_view": 0}
    if request.method == "POST":
        values = _class_form_values()
        errors = _validate_class(values)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                """INSERT INTO classes (name, grade, major, head_teacher_id, allow_student_view)
                   VALUES (%s, %s, %s, %s, %s)""",
                (
                    values["name"],
                    values["grade"],
                    values["major"],
                    values["head_teacher_id"],
                    values["allow_student_view"],
                ),
            )
            flash(f"班级“{values['name']}”创建成功", "success")
            return redirect(url_for("admin.classes"))
    return render_template(
        "admin/class_form.html",
        values=values,
        teachers=list_teachers(),
        majors=list_majors(),
        class_row=None,
    )


@bp.route("/classes/<int:class_id>/edit", methods=["GET", "POST"])
def class_edit(class_id):
    """修改某个班级的信息。"""
    class_row = get_class(class_id)
    if not class_row:
        abort(404)
    values = {
        "name": class_row["name"],
        "grade": class_row["grade"],
        "major": class_row["major"],
        "head_teacher_id": class_row["head_teacher_id"] or "",
        "allow_student_view": class_row["allow_student_view"],
    }
    if request.method == "POST":
        values = _class_form_values()
        errors = _validate_class(values, class_id)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                """UPDATE classes SET name = %s, grade = %s, major = %s, head_teacher_id = %s,
                          allow_student_view = %s WHERE id = %s""",
                (
                    values["name"],
                    values["grade"],
                    values["major"],
                    values["head_teacher_id"],
                    values["allow_student_view"],
                    class_id,
                ),
            )
            flash("班级信息已更新", "success")
            return redirect(url_for("admin.classes"))
    return render_template(
        "admin/class_form.html",
        values=values,
        teachers=list_teachers(),
        majors=list_majors(),
        class_row=class_row,
    )


@bp.route("/classes/<int:class_id>/delete", methods=["POST"])
def class_delete(class_id):
    """删除指定班级（POST 请求）。"""
    class_row = get_class(class_id)
    if not class_row:
        abort(404)
    count = query_one("SELECT COUNT(*) AS n FROM students WHERE class_id = %s", (class_id,))["n"]
    if count:
        flash(f"该班还有 {count} 名学生，不能删除。请先处理学生数据。", "danger")
    else:
        execute("DELETE FROM classes WHERE id = %s", (class_id,))
        flash("班级已删除", "success")
    return redirect(url_for("admin.classes"))


# --------------------------------------------------------------------------
# 教师
# --------------------------------------------------------------------------
@bp.route("/teachers")
def teachers():
    """教师账号列表页。"""
    rows = list_teachers()
    for row in rows:
        row["assignments"] = get_teacher_assignments(row["id"])
    return render_template("admin/teachers.html", teachers=rows)


@bp.route("/teachers/new", methods=["GET", "POST"])
def teacher_new():
    """新建教师账号。"""
    values = {"username": "", "real_name": ""}
    if request.method == "POST":
        values["username"] = request.form.get("username", "").strip()
        values["real_name"] = request.form.get("real_name", "").strip()
        errors = []
        if not USERNAME_RE.match(values["username"]):
            errors.append("登录账号需为 3~30 位字母、数字或下划线")
        if not values["real_name"]:
            errors.append("教师姓名不能为空")
        if query_one("SELECT id FROM users WHERE username = %s", (values["username"],)):
            errors.append("该登录账号已被使用")
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            teacher_id = execute(
                """INSERT INTO users (username, password_hash, real_name, role)
                   VALUES (%s, %s, %s, 'teacher')""",
                (values["username"], generate_password_hash(DEFAULT_PASSWORD), values["real_name"]),
            )
            flash(f"教师账号已创建，初始密码 {DEFAULT_PASSWORD}", "success")
            return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))
    return render_template("admin/teacher_form.html", values=values, teacher=None)


@bp.route("/teachers/<int:teacher_id>")
def teacher_detail(teacher_id):
    """查看某位教师的详情与任课安排。"""
    teacher = get_teacher(teacher_id)
    if not teacher:
        abort(404)
    head_class = query_one("SELECT id, name FROM classes WHERE head_teacher_id = %s", (teacher_id,))
    return render_template(
        "admin/teacher_detail.html",
        teacher=teacher,
        head_class=head_class,
        assignments=get_teacher_assignments(teacher_id),
        classes=list_classes(),
        subjects=get_subjects(),
    )


@bp.route("/teachers/<int:teacher_id>/edit", methods=["GET", "POST"])
def teacher_edit(teacher_id):
    """修改教师的基本信息。"""
    teacher = get_teacher(teacher_id)
    if not teacher:
        abort(404)
    values = {"username": teacher["username"], "real_name": teacher["real_name"]}
    if request.method == "POST":
        values["username"] = request.form.get("username", "").strip()
        values["real_name"] = request.form.get("real_name", "").strip()
        errors = []
        if not USERNAME_RE.match(values["username"]):
            errors.append("登录账号需为 3~30 位字母、数字或下划线")
        if not values["real_name"]:
            errors.append("教师姓名不能为空")
        if query_one(
            "SELECT id FROM users WHERE username = %s AND id <> %s",
            (values["username"], teacher_id),
        ):
            errors.append("该登录账号已被使用")
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                "UPDATE users SET username = %s, real_name = %s WHERE id = %s",
                (values["username"], values["real_name"], teacher_id),
            )
            flash("教师信息已更新", "success")
            return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))
    return render_template("admin/teacher_form.html", values=values, teacher=teacher)


@bp.route("/teachers/<int:teacher_id>/reset-password", methods=["POST"])
def teacher_reset_password(teacher_id):
    """管理员重置该教师的登录密码。"""
    if not get_teacher(teacher_id):
        abort(404)
    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (generate_password_hash(DEFAULT_PASSWORD), teacher_id),
    )
    flash(f"密码已重置为 {DEFAULT_PASSWORD}", "success")
    return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))


@bp.route("/teachers/<int:teacher_id>/assignments/add", methods=["POST"])
def assignment_add(teacher_id):
    """给某位教师添加一条“教某班某科”的任课安排。"""
    if not get_teacher(teacher_id):
        abort(404)
    try:
        class_id = int(request.form.get("class_id", ""))
        subject_id = int(request.form.get("subject_id", ""))
    except ValueError:
        flash("请选择班级和科目", "danger")
        return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))
    if not get_class(class_id) or not query_one("SELECT id FROM subjects WHERE id = %s", (subject_id,)):
        flash("班级或科目不存在", "danger")
    else:
        try:
            execute(
                """INSERT INTO teaching_assignments (teacher_id, class_id, subject_id)
                   VALUES (%s, %s, %s)""",
                (teacher_id, class_id, subject_id),
            )
            flash("任课关系已添加", "success")
        except pymysql.err.IntegrityError:
            flash("该任课关系已存在", "warning")
    return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))


@bp.route("/teachers/<int:teacher_id>/assignments/<int:assignment_id>/delete", methods=["POST"])
def assignment_delete(teacher_id, assignment_id):
    """删除教师的某条任课安排。"""
    execute(
        "DELETE FROM teaching_assignments WHERE id = %s AND teacher_id = %s",
        (assignment_id, teacher_id),
    )
    flash("任课关系已移除", "success")
    return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))


# --------------------------------------------------------------------------
# 学生
# --------------------------------------------------------------------------
@bp.route("/students")
def students():
    """学生账号列表页，支持按班级和姓名/学号筛选。"""
    class_id = request.args.get("class_id", type=int)
    keyword = request.args.get("q", "").strip()
    return render_template(
        "admin/students.html",
        students=list_students(class_id, keyword or None),
        classes=list_classes(),
        class_id=class_id,
        keyword=keyword,
    )


def _student_form_values():
    """读取并整理学生表单提交值。"""
    return {
        "student_no": request.form.get("student_no", "").strip(),
        "real_name": request.form.get("real_name", "").strip(),
        "class_id": request.form.get("class_id", "").strip(),
        "gender": request.form.get("gender", "未知"),
    }


def _validate_student(values, student_id=None, user_id=None):
    """校验学生表单（学号、姓名、班级等），返回错误提示。"""
    errors = []
    if not values["student_no"]:
        errors.append("学号不能为空")
    elif len(values["student_no"]) > 30:
        errors.append("学号不能超过 30 个字符")
    if not values["real_name"]:
        errors.append("姓名不能为空")
    try:
        values["class_id"] = int(values["class_id"])
    except (TypeError, ValueError):
        values["class_id"] = None
        errors.append("请选择班级")
    if values["gender"] not in ("男", "女", "未知"):
        values["gender"] = "未知"
    if values["class_id"] and not get_class(values["class_id"]):
        errors.append("班级不存在")

    duplicate_no = query_one(
        "SELECT id FROM students WHERE student_no = %s AND id <> %s",
        (values["student_no"], student_id or 0),
    )
    if duplicate_no:
        errors.append("该学号已存在")
    duplicate_user = query_one(
        "SELECT id FROM users WHERE username = %s AND id <> %s",
        (values["student_no"], user_id or 0),
    )
    if duplicate_user:
        errors.append("该学号已被其他账号使用")
    return errors


@bp.route("/students/new", methods=["GET", "POST"])
def student_new():
    """新建学生账号。"""
    values = {"student_no": "", "real_name": "", "class_id": request.args.get("class_id", ""), "gender": "未知"}
    if request.method == "POST":
        values = _student_form_values()
        errors = _validate_student(values)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            try:
                with transaction() as cursor:
                    cursor.execute(
                        """INSERT INTO users (username, password_hash, real_name, role)
                           VALUES (%s, %s, %s, 'student')""",
                        (values["student_no"], generate_password_hash(DEFAULT_PASSWORD), values["real_name"]),
                    )
                    user_id = cursor.lastrowid
                    cursor.execute(
                        """INSERT INTO students (user_id, student_no, class_id, gender)
                           VALUES (%s, %s, %s, %s)""",
                        (user_id, values["student_no"], values["class_id"], values["gender"]),
                    )
            except pymysql.err.IntegrityError:
                flash("学号或账号已存在，请检查后重试", "danger")
            else:
                flash(f"学生账号已创建，初始密码 {DEFAULT_PASSWORD}", "success")
                return redirect(url_for("admin.students", class_id=values["class_id"]))
    return render_template(
        "admin/student_form.html", values=values, classes=list_classes(), student=None
    )


@bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
def student_edit(student_id):
    """修改某个学生的信息。"""
    student = query_one("SELECT * FROM students WHERE id = %s", (student_id,))
    if not student:
        abort(404)
    user = query_one("SELECT * FROM users WHERE id = %s", (student["user_id"],))
    values = {
        "student_no": student["student_no"],
        "real_name": user["real_name"],
        "class_id": student["class_id"],
        "gender": student["gender"],
    }
    if request.method == "POST":
        values = _student_form_values()
        errors = _validate_student(values, student_id, student["user_id"])
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            try:
                with transaction() as cursor:
                    cursor.execute(
                        "UPDATE users SET username = %s, real_name = %s WHERE id = %s",
                        (values["student_no"], values["real_name"], student["user_id"]),
                    )
                    cursor.execute(
                        """UPDATE students SET student_no = %s, class_id = %s, gender = %s
                           WHERE id = %s""",
                        (values["student_no"], values["class_id"], values["gender"], student_id),
                    )
            except pymysql.err.IntegrityError:
                flash("学号已被使用，请检查后重试", "danger")
            else:
                flash("学生信息已更新", "success")
                return redirect(url_for("admin.students", class_id=values["class_id"]))
    return render_template(
        "admin/student_form.html", values=values, classes=list_classes(), student=student
    )


@bp.route("/students/<int:student_id>/reset-password", methods=["POST"])
def student_reset_password(student_id):
    """管理员重置该学生的登录密码。"""
    student = query_one("SELECT user_id FROM students WHERE id = %s", (student_id,))
    if not student:
        abort(404)
    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (generate_password_hash(DEFAULT_PASSWORD), student["user_id"]),
    )
    flash(f"密码已重置为 {DEFAULT_PASSWORD}", "success")
    return redirect(request.referrer or url_for("admin.students"))


@bp.route("/students/bulk", methods=["GET", "POST"])
def students_bulk():
    """批量新建/导入学生账号。"""
    classes = list_classes()
    class_id = request.values.get("class_id", "").strip()
    text = ""
    if request.method == "POST":
        text = request.form.get("rows", "")
        try:
            class_id_int = int(class_id)
        except ValueError:
            class_id_int = None
        if not class_id_int or not get_class(class_id_int):
            flash("请选择班级", "danger")
        else:
            records = []
            errors = []
            seen = set()
            for line_no, raw in enumerate(text.splitlines(), start=1):
                line = raw.strip()
                if not line:
                    continue
                parts = re.split(r"[\s,，\t]+", line)
                if len(parts) < 2:
                    errors.append(f"第 {line_no} 行格式错误，应为：学号 姓名 [性别]")
                    continue
                student_no, real_name = parts[0], parts[1]
                gender = parts[2] if len(parts) > 2 else "未知"
                if gender not in ("男", "女", "未知"):
                    gender = "未知"
                if student_no in seen:
                    errors.append(f"第 {line_no} 行学号 {student_no} 重复")
                    continue
                seen.add(student_no)
                records.append((student_no, real_name, gender))

            if not records and not errors:
                errors.append("请至少输入一行学生信息")

            if records:
                placeholders = ",".join(["%s"] * len(records))
                existing = query_all(
                    f"SELECT student_no FROM students WHERE student_no IN ({placeholders})",
                    tuple(r[0] for r in records),
                )
                existing_users = query_all(
                    f"SELECT username FROM users WHERE username IN ({placeholders})",
                    tuple(r[0] for r in records),
                )
                taken = {row["student_no"] for row in existing} | {row["username"] for row in existing_users}
                for student_no, _, _ in records:
                    if student_no in taken:
                        errors.append(f"学号 {student_no} 已存在")
                if len({r[0] for r in records}) != len(records):
                    errors.append("输入中存在重复学号")

            if errors:
                for error in errors[:10]:
                    flash(error, "danger")
                if len(errors) > 10:
                    flash(f"还有 {len(errors) - 10} 条错误未显示", "danger")
            else:
                password_hash = generate_password_hash(DEFAULT_PASSWORD)
                try:
                    with transaction() as cursor:
                        for student_no, real_name, gender in records:
                            cursor.execute(
                                """INSERT INTO users (username, password_hash, real_name, role)
                                   VALUES (%s, %s, %s, 'student')""",
                                (student_no, password_hash, real_name),
                            )
                            user_id = cursor.lastrowid
                            cursor.execute(
                                """INSERT INTO students (user_id, student_no, class_id, gender)
                                   VALUES (%s, %s, %s, %s)""",
                                (user_id, student_no, class_id_int, gender),
                            )
                except pymysql.err.IntegrityError:
                    flash("导入失败：存在重复学号，请刷新后重试", "danger")
                else:
                    flash(f"成功添加 {len(records)} 名学生，初始密码 {DEFAULT_PASSWORD}", "success")
                    return redirect(url_for("admin.students", class_id=class_id_int))

    return render_template(
        "admin/students_bulk.html", classes=classes, class_id=class_id, text=text
    )


# --------------------------------------------------------------------------
# 考试
# --------------------------------------------------------------------------
@bp.route("/exams")
def exams():
    """考试管理列表页。"""
    return render_template("admin/exams.html", exams=list_exams_with_counts())


def _exam_form_values():
    """读取并整理考试表单提交值。"""
    return {
        "name": request.form.get("name", "").strip(),
        "exam_date": request.form.get("exam_date", "").strip(),
        "term": request.form.get("term", "").strip(),
        "remark": request.form.get("remark", "").strip(),
    }


def _validate_exam(values, exam_id=None):
    """校验考试表单（名称、日期等），返回错误提示。"""
    errors = []
    if not values["name"]:
        errors.append("考试名称不能为空")
    try:
        datetime.strptime(values["exam_date"], "%Y-%m-%d")
    except ValueError:
        errors.append("考试日期格式应为 YYYY-MM-DD")
    if query_one(
        "SELECT id FROM exams WHERE name = %s AND exam_date = %s AND id <> %s",
        (values["name"], values["exam_date"], exam_id or 0),
    ):
        errors.append("同一天已存在同名考试")
    return errors


@bp.route("/exams/new", methods=["GET", "POST"])
def exam_new():
    """新增一场考试。"""
    values = {"name": "", "exam_date": datetime.now().strftime("%Y-%m-%d"), "term": "", "remark": ""}
    if request.method == "POST":
        values = _exam_form_values()
        errors = _validate_exam(values)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                """INSERT INTO exams (name, exam_date, term, remark, created_by)
                   VALUES (%s, %s, %s, %s, %s)""",
                (values["name"], values["exam_date"], values["term"], values["remark"], g.user["id"]),
            )
            flash("考试创建成功，教师现在可以录入成绩", "success")
            return redirect(url_for("admin.exams"))
    return render_template("admin/exam_form.html", values=values, exam=None)


@bp.route("/exams/<int:exam_id>/edit", methods=["GET", "POST"])
def exam_edit(exam_id):
    """修改某场考试的信息。"""
    exam = query_one("SELECT * FROM exams WHERE id = %s", (exam_id,))
    if not exam:
        abort(404)
    values = {
        "name": exam["name"],
        "exam_date": exam["exam_date"].strftime("%Y-%m-%d"),
        "term": exam["term"] or "",
        "remark": exam["remark"] or "",
    }
    if request.method == "POST":
        values = _exam_form_values()
        errors = _validate_exam(values, exam_id)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                """UPDATE exams SET name = %s, exam_date = %s, term = %s, remark = %s
                   WHERE id = %s""",
                (values["name"], values["exam_date"], values["term"], values["remark"], exam_id),
            )
            flash("考试信息已更新", "success")
            return redirect(url_for("admin.exams"))
    return render_template("admin/exam_form.html", values=values, exam=exam)


@bp.route("/exams/<int:exam_id>/delete", methods=["POST"])
def exam_delete(exam_id):
    """删除指定考试（POST 请求）。"""
    exam = query_one("SELECT name FROM exams WHERE id = %s", (exam_id,))
    if not exam:
        abort(404)
    count = query_one("SELECT COUNT(*) AS n FROM scores WHERE exam_id = %s", (exam_id,))["n"]
    execute("DELETE FROM exams WHERE id = %s", (exam_id,))
    flash(f"考试“{exam['name']}”及其 {count} 条成绩已删除", "success")
    return redirect(url_for("admin.exams"))

#====================================================================
# 文件 05：blueprints\auth_routes.py
# 位置：学情罗盘-离线注释版\app\blueprints\auth_routes.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“登录/退出/改密码”三个页面的具体处理逻辑。
# 用户在登录框输入账号密码点登录，就是由这里核对并放行；退出登录、
# 修改密码也都在这个文件里。
# ============================================================

from flask import (
    Blueprint,      # 分区工具
    flash,          # 页面弹提示
    g,              # 请求临时储物盒（存当前登录用户）
    redirect,       # 跳转页面
    render_template,# 渲染网页模板
    request,        # 读取浏览器发来的表单和网址参数
    session,        # 登录状态小本子
    url_for,        # 按路由名生成网址
)

from auth import (
    login_required,    # “必须登录”装饰器
    update_password,   # 修改密码函数
    verify_password,   # 校验旧密码函数
)
from comment_ai import (
    PROVIDERS,
    clear_ai_config,
    describe_ai_config,
    save_ai_config,
    verify_key,
)
from db import query_one                      # 查一条记录
from werkzeug.security import check_password_hash  # 比对密码哈希

bp = Blueprint("auth", __name__)   # 注册成登录区蓝图


def _apply_ai_settings(form, user):
    """登录成功后处理登录页的“AI 评语接入”控件。

    返回 [(提示类型, 提示文字)]，由调用方 flash 出去。
    规则：留空=不改动；勾选“清除”=删配置；只有教师/管理员能保存；
    Key 必须先通过一次真实请求验证成功才落盘，避免答辩现场存进坏 Key。
    """
    messages = []

    if form.get("ai_clear"):
        clear_ai_config()
        messages.append(("info", "已清除保存的 API Key，评语将使用本地规则引擎"))
        return messages

    api_key = (form.get("ai_api_key") or "").strip()
    if not api_key:
        return messages     # 没填就保持原样，不动现有配置

    if user["role"] not in ("admin", "teacher"):
        messages.append(("warning", "学生账号不能修改 AI 接入配置，请用教师或管理员账号登录后设置"))
        return messages

    provider = form.get("ai_provider") or "deepseek"
    if provider not in PROVIDERS:
        provider = "custom"
    preset = PROVIDERS[provider]
    base_url = (form.get("ai_base_url") or preset["base_url"]).strip()
    model = (form.get("ai_model") or preset["model"]).strip()

    ok, reason = verify_key(api_key, base_url, model)
    if not ok:
        messages.append(("danger", "AI 未接入：%s。（Key 没有保存，可修正后重新登录）" % reason))
        return messages

    save_ai_config({
        "provider": provider,
        "provider_label": preset["label"],
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
        "enabled": form.get("ai_enabled") == "1",
    })
    messages.append((
        "success",
        "AI 已接入（%s / %s，Key %s）：点“AI 生成评语”时优先使用在线模型，失败自动降级规则引擎"
        % (preset["label"], model, mask_tail(api_key)),
    ))
    return messages


def mask_tail(api_key):
    """提示里只露 Key 末尾 4 位。"""
    return "****" + api_key[-4:] if len(api_key) > 8 else "****"


def _safe_next(target):
    """判断“登录后要跳回的地址”是否安全：必须是以 / 开头的站内地址，
    且不能是 // 开头的外部网址（防止被人利用跳到钓鱼网站）。不安全就返回 None。"""
    return target if target and target.startswith("/") and not target.startswith("//") else None


@bp.route("/login", methods=["GET", "POST"])
def login():
    """登录页：打开页面（GET）显示登录框；提交表单（POST）核对账号密码。"""
    if g.user:   # 已经登录了，就直接跳到对应角色的首页，不用再登
        return redirect(url_for(f"{g.user['role']}.dashboard"))

    if request.method == "POST":   # 用户点了“登录”按钮，提交了表单
        username = request.form.get("username", "").strip()   # 取出账号，去掉空格
        password = request.form.get("password", "")          # 取出密码
        # 按账号去数据库查这个用户（含密码哈希、是否启用）
        user = query_one(
            "SELECT id, username, real_name, role, password_hash, is_active FROM users WHERE username = %s",
            (username,),
        )
        # 条件齐全：查到用户、账号启用、密码哈希比对通过
        if user and user["is_active"] and check_password_hash(user["password_hash"], password):
            session.clear()                       # 先清空旧登录状态
            session["user_id"] = user["id"]       # 把用户编号写进小本子，表示已登录
            # 按角色取一个中文称呼，用于欢迎提示
            role_label = {"admin": "管理员", "teacher": "老师", "student": "同学"}.get(user["role"], "")
            flash(f"欢迎回来，{user['real_name']}（{role_label}）", "success")
            # 处理登录页填写的 AI 接入信息（留空则不改动已有配置）
            for category, message in _apply_ai_settings(request.form, user):
                flash(message, category)
            # 取出“登录后要跳回的地址”，安全才跳
            target = _safe_next(request.args.get("next") or request.form.get("next"))
            if target:
                return redirect(target)
            # 没有指定地址，就跳到该角色自己的首页
            return redirect(url_for(f"{user['role']}.dashboard"))
        # 账号或密码不对：弹错误提示，停留在登录页
        flash("账号或密码错误，请重新输入", "danger")

    # GET 或登录失败后，渲染登录框页面，并把要跳回的地址传给模板
    return render_template(
        "auth/login.html",
        next=_safe_next(request.args.get("next")),
        ai_status=describe_ai_config(),
        providers=PROVIDERS,
    )


@bp.route("/logout", methods=["POST"])
def logout():
    """退出登录：清空小本子里的登录状态，跳回登录页。"""
    session.clear()
    flash("已安全退出登录", "info")
    return redirect(url_for("auth.login"))


@bp.route("/password", methods=["GET", "POST"])
@login_required   # 必须登录才能访问改密码页
def change_password():
    """修改密码页：检查旧密码、新密码长度、两次输入是否一致，通过后保存新密码。"""
    if request.method == "POST":   # 提交了改密码表单
        old_password = request.form.get("old_password", "")       # 原密码
        new_password = request.form.get("new_password", "")       # 新密码
        confirm_password = request.form.get("confirm_password", "")  # 确认新密码

        if not verify_password(g.user["id"], old_password):
            flash("原密码不正确", "danger")                        # 原密码不对
        elif len(new_password) < 6:
            flash("新密码至少 6 位", "danger")                    # 新密码太短
        elif new_password != confirm_password:
            flash("两次输入的新密码不一致", "danger")              # 两次输入对不上
        elif new_password == old_password:
            flash("新密码不能与原密码相同", "warning")             # 新密码不能和旧的一样
        else:
            update_password(g.user["id"], new_password)          # 全部通过：保存新密码
            flash("密码修改成功，下次请使用新密码登录", "success")
            return redirect(url_for(f"{g.user['role']}.dashboard"))

    # GET 或校验未通过：渲染改密码页面
    return render_template("auth/change_password.html")

#====================================================================
# 文件 06：blueprints\student.py
# 位置：学情罗盘-离线注释版\app\blueprints\student.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“学生端页面”的路由文件。学生登录后访问的页面都在这里：
# 个人成绩主页（雷达图 + 趋势图）、历次考试列表、单次考试详情、
# 以及班主任开放后的班级成绩榜。每个 @bp.route 对应一个网址。
# ============================================================

"""学生端：个人成绩、趋势图、雷达图，以及班主任开放后的班级成绩。"""
from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from db import query_one
from services import (
    class_average_rates,
    class_matrix,
    get_class,
    get_exam,
    get_student_by_user,
    get_subjects,
    latest_exam,
    list_exams_desc,
    major_class_ranking,
    major_matrix,
    student_exam_data,
    student_history,
    student_major_data,
    student_trend_data,
    subject_rank,
    subject_stats,
    total_stats,
)

# 新建一个蓝图，网址前缀为 /student
bp = Blueprint("student", __name__, url_prefix="/student")


@bp.before_request
def require_student():
    """每次访问学生端页面前先检查：没登录就跳登录页；不是学生账号就拒绝。"""
    if g.user is None:
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] != "student":
        abort(403, description="只有学生账号可以访问该页面。")


def _current_student():
    """根据当前登录账号找到对应的学生记录，找不到就报错。"""
    student = get_student_by_user(g.user["id"])
    if not student:
        abort(403, description="当前账号没有关联学生信息，请联系教务。")
    return student


def _pick_exam(exam_id=None):
    """选择本次查看的考试：给了编号就按编号查，没给就默认取最新一场，并返回考试列表。"""
    exams = list_exams_desc()
    if exam_id:
        exam = get_exam(exam_id)
        if not exam:
            abort(404)
        return exam, exams
    return (exams[0] if exams else None), exams


@bp.route("/")
def dashboard():
    """学生主页：个人本次成绩雷达图、与班级/专业平均对比、历次趋势。"""
    student = _current_student()
    exam, exams = _pick_exam(request.args.get("exam_id", type=int))
    major = student.get("major") or ""
    major_grade = student.get("grade") or ""
    baseline = request.args.get("baseline") == "major"   # 是否以专业平均为对比基准
    data = None
    major_data = None
    history = []
    chart_payload = None
    if exam:
        data = student_exam_data(student["id"], exam["id"], student["class_id"])
        if major and major != "未设置":
            major_data = student_major_data(student["id"], exam["id"], major, major_grade)
        if baseline and not major_data:
            baseline = False
        if data:
            # 对比基准：专业平均或班级平均
            active_stats = major_data["stats"] if baseline else data["stats"]
            active_total = major_data["total"] if baseline else data["total"]
            baseline_label = "本年级专业平均" if baseline else "班级平均"
            own_rates = []
            compare_rates = []
            indicators = []
            subject_rates = []
            own_dist = {
                "absent": 0,
                "missing": 0,
                "bands": [0, 0, 0, 0],
                "total": len(data["matrix"]["subjects"]),
                "centerLabel": "科目",
                "unit": "科",
            }
            # 逐科目算“我的得分率”，并按得分率归入四档
            for subject in data["matrix"]["subjects"]:
                indicators.append(subject["name"])
                item = data["student"]["scores"][subject["id"]]
                full_score = float(subject["full_score"])
                if item["recorded"] and not item["absent"]:
                    rate_pct = round(float(item["score"]) / full_score * 100, 1)
                    own_rates.append(rate_pct)
                    subject_rates.append({"name": subject["name"], "rate": rate_pct})
                    rate = float(item["score"]) / full_score
                    if rate < 0.60:
                        own_dist["bands"][0] += 1
                    elif rate < 0.80:
                        own_dist["bands"][1] += 1
                    elif rate < 0.90:
                        own_dist["bands"][2] += 1
                    else:
                        own_dist["bands"][3] += 1
                else:
                    own_rates.append(0)
                    subject_rates.append({"name": subject["name"], "rate": 0})
                    if item["recorded"] and item["absent"]:
                        own_dist["absent"] += 1
                    else:
                        own_dist["missing"] += 1
                stat = active_stats[subject["id"]]
                compare_rates.append(round((stat["average"] or 0) / full_score * 100, 1))
            trend = student_trend_data(student["id"], student["class_id"], major=major or None, grade=major_grade)
            if baseline:
                for subject in trend["subjects"]:
                    subject["average"] = subject.get("major_average") or []
                trend["total"]["average"] = trend["total"].get("major_average") or []
            subject_rates.sort(key=lambda item: item["rate"], reverse=True)
            # 把雷达图、分布图、各科得分率、趋势图打包交给模板
            chart_payload = {
                "radar": {
                    "indicators": indicators,
                    "series": [
                        {"name": "我的得分率", "values": own_rates},
                        {"name": baseline_label, "values": compare_rates},
                    ],
                },
                "own_distribution": own_dist,
                "subject_rates": subject_rates,
                "trend": trend,
                "baseline": "major" if baseline else "class",
            }
        history = student_history(student["id"], student["class_id"], major=major or None, grade=major_grade)
    # 本场考试的班主任评语（表 student_remarks；只展示“已通过审批”的，草稿不可见）
    remark = None
    if exam:
        remark = query_one(
            "SELECT tag, comment FROM student_remarks"
            " WHERE student_id = %s AND exam_id = %s AND review_status = '已通过'",
            (student["id"], exam["id"]),
        )
    return render_template(
        "student/dashboard.html",
        student=student,
        exam=exam,
        exams=exams,
        data=data,
        remark=remark,
        major_data=major_data,
        major_name=major,
        major_grade=major_grade,
        major_rank=major_data["student"]["rank"] if major_data else None,
        baseline="major" if baseline else "class",
        baseline_label="本年级专业平均" if baseline else "班级平均",
        active_total=major_data["total"] if baseline and major_data else (data["total"] if data else None),
        history=history[-5:],
        chart_payload=chart_payload,
    )


@bp.route("/exams")
def exams():
    """历次考试列表页：展示本人每次考试的成绩与班级平均。"""
    student = _current_student()
    history = student_history(
        student["id"], student["class_id"],
        major=student.get("major") or None,
        grade=student.get("grade") or "",
    )
    return render_template(
        "student/exams.html",
        student=student,
        history=history,
        subjects=get_subjects(),
    )


@bp.route("/exams/<int:exam_id>")
def exam_detail(exam_id):
    """单次考试详情页：本人各科成绩与雷达图，对比班级或专业平均。"""
    student = _current_student()
    exam = get_exam(exam_id)
    if not exam:
        abort(404)
    data = student_exam_data(student["id"], exam_id, student["class_id"])
    if not data:
        abort(404)
    major = student.get("major") or ""
    major_grade = student.get("grade") or ""
    baseline = request.args.get("baseline") == "major"
    major_data = student_major_data(student["id"], exam_id, major, major_grade) if major and major != "未设置" else None
    if baseline and not major_data:
        baseline = False
    active_stats = major_data["stats"] if baseline else data["stats"]
    active_total = major_data["total"] if baseline else data["total"]
    baseline_label = "本年级专业平均" if baseline else "班级平均"
    # 组装雷达图：我的得分率 vs 对比基准得分率
    chart_payload = {
        "radar": {
            "indicators": [s["name"] for s in data["matrix"]["subjects"]],
            "series": [
                {
                    "name": "我的得分率",
                    "values": [
                        round(float(data["student"]["scores"][s["id"]]["score"]) / float(s["full_score"]) * 100, 1)
                        if data["student"]["scores"][s["id"]]["recorded"]
                        and not data["student"]["scores"][s["id"]]["absent"]
                        else 0
                        for s in data["matrix"]["subjects"]
                    ],
                },
                {
                    "name": baseline_label,
                    "values": [
                        round((active_stats[s["id"]]["average"] or 0) / float(s["full_score"]) * 100, 1)
                        for s in data["matrix"]["subjects"]
                    ],
                },
            ],
        }
    }
    return render_template(
        "student/exam_detail.html",
        student=student,
        exam=exam,
        data=data,
        stats=active_stats,
        total=active_total,
        major_data=major_data,
        major_name=major,
        major_grade=major_grade,
        major_rank=major_data["student"]["rank"] if major_data else None,
        baseline="major" if baseline else "class",
        baseline_label=baseline_label,
        subjects=data["matrix"]["subjects"],
        chart_payload=chart_payload,
    )


@bp.route("/class")
def class_view():
    """班级成绩页：班主任开放后学生可看本班榜单、分布与专业排名。"""
    student = _current_student()
    class_row = get_class(student["class_id"])
    # 只有学生端受 allow_student_view 控制；
    # 班主任/任课教师通过教师端路由查看，不受该开关影响。
    if not class_row["allow_student_view"]:
        return render_template("student/class_locked.html", student=student, class_row=class_row)

    exam, exams = _pick_exam(request.args.get("exam_id", type=int))
    if not exam:
        return render_template(
            "student/class_view.html",
            student=student,
            class_row=class_row,
            exam=None,
            exams=[],
            matrix=None,
            total=None,
            chart_payload=None,
        )

    matrix = class_matrix(student["class_id"], exam["id"])
    total = total_stats(matrix)
    major = class_row.get("major") or ""
    major_grade = class_row.get("grade") or ""
    major_data = None
    class_major_rank = None
    # 若有专业阶段，给每个学生补上专业名次，并算出本班在专业里的排名
    if major and major != "未设置":
        major_data = major_matrix(major, exam["id"], major_grade)
        major_lookup = {s["id"]: s for s in major_data["students"]}
        for row in matrix["students"]:
            stage = major_lookup.get(row["id"])
            row["major_rank"] = stage["rank"] if stage else None
        ranking = major_class_ranking(major, exam["id"], grade=major_grade)
        class_major_rank = next(
            (item["rank"] for item in ranking["rows"] if item["class_id"] == student["class_id"]),
            None,
        )
    # 七科齐全的学生按总分排好，供榜单打榜
    complete = sorted(
        [s for s in matrix["students"] if s["complete"]],
        key=lambda s: (s["rank"] or 9999, s["student_no"]),
    )
    # 逐科目准备分数段分布图数据
    distributions = []
    for subject in matrix["subjects"]:
        stat = subject_stats(matrix, subject["id"])
        distributions.append(
            {
                "id": f"class-dist-{subject['id']}",
                "title": f"{subject['name']}（满分 {float(subject['full_score']):g}）",
                "data": {
                    "absent": stat["distribution"]["absent"],
                    "missing": stat["distribution"]["missing"],
                    "bands": stat["distribution"]["bands"],
                    "total": stat["distribution"]["total"],
                },
            }
        )
    # 打包榜单、总分分布、各科分布、各科平均得分率
    chart_payload = {
        "ranking": {
            "names": [s["name"] for s in complete],
            "values": [s["total"] for s in complete],
        },
        "total_distribution": {
            "absent": total["distribution"]["absent"],
            "missing": total["distribution"]["missing"],
            "bands": total["distribution"]["bands"],
            "total": total["distribution"]["total"],
        },
        "distributions": distributions,
        "average_rates": class_average_rates(matrix),
    }
    ordered_students = sorted(
        matrix["students"],
        key=lambda s: (s["rank"] is None, s["rank"] or 0, s["student_no"]),
    )
    return render_template(
        "student/class_view.html",
        student=student,
        class_row=class_row,
        exam=exam,
        exams=exams,
        matrix=matrix,
        total=total,
        ordered_students=ordered_students,
        chart_payload=chart_payload,
        major_name=major,
        major_grade=major_grade,
        major_data=major_data,
        class_major_rank=class_major_rank,
    )

#====================================================================
# 文件 07：blueprints\sync_api.py
# 位置：学情罗盘-离线注释版\app\blueprints\sync_api.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 局域网自动同步的“对端接口”。手机连同一个 WiFi 时，直接调这几个接口：
#   GET  /sync-api/ping?token=xxx   测一下能不能连上电脑
#   GET  /sync-api/pull?token=xxx   把电脑端的数据包拉过去（手机合并到本地）
#   POST /sync-api/push             把手机端的数据包推过来（电脑合并）
# 这里不要求登录 Cookie（手机不是浏览器会话），改用「同步口令」校验：
#   口令写在 .env 的 SYNC_TOKEN 里，随便改一串别人猜不到的就安全了。
# 数据本身只有成绩和评语，不含账号密码。
# ============================================================

from flask import Blueprint, current_app, jsonify, request

from db import query_all, transaction
from sync_merge import build_package, merge_package

syncapi = Blueprint("syncapi", __name__, url_prefix="/sync-api")


def _token_ok(value):
    """校验口令：和配置里的一致才算通过。"""
    expected = current_app.config.get("SYNC_TOKEN") or ""
    return bool(expected) and value == expected


def _operator_id():
    """同步写入时用哪个账号记 updated_by：优先用配置里的同步账号，否则取第一个教师。"""
    row = query_all("SELECT id FROM users WHERE role = 'teacher' ORDER BY id LIMIT 1")
    return row[0]["id"] if row else None


@syncapi.get("/ping")
def ping():
    """连通性测试：手机点「测试连接」时先打这个。"""
    if not _token_ok(request.args.get("token", "")):
        return jsonify({"ok": False, "reason": "口令不对"}), 403
    return jsonify({"ok": True, "server": "luopan", "mode": "desktop"})


@syncapi.get("/pull")
def pull():
    """电脑把数据包交给手机（手机随后合并进本地 SQLite）。"""
    if not _token_ok(request.args.get("token", "")):
        return jsonify({"ok": False, "reason": "口令不对"}), 403
    return jsonify({"ok": True, "package": build_package(query_all, source="desktop")})


@syncapi.post("/push")
def push():
    """手机把数据包推给电脑，电脑合并进 MySQL，并把合并统计返回给手机显示。"""
    body = request.get_json(silent=True) or {}
    if not _token_ok(body.get("token", "")):
        return jsonify({"ok": False, "reason": "口令不对"}), 403
    try:
        result = merge_package(body.get("package") or {}, _operator_id(), query_all, transaction)
    except Exception as exc:              # noqa: BLE001
        current_app.logger.exception("局域网同步合并失败")
        return jsonify({"ok": False, "reason": str(exc)}), 400
    return jsonify({"ok": True, "result": result})

#====================================================================
# 文件 08：blueprints\teacher.py
# 位置：学情罗盘-离线注释版\app\blueprints\teacher.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“教师端页面”的路由文件。老师登录后看到的班级分析、Excel 成绩导入、
# 单科/单个学生成绩修改都由这里处理。每个 @bp.route 对应一个网址，
# 函数名就是这个网址要做的事；真正的统计数字都从 services.py 取。
# ============================================================
"""教师端：班级分析、Excel 导入、单科/整班成绩修改。"""
import json
import socket
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)

from comment_ai import build_summary, generate_comment, pick_tag
from db import execute, query_all, query_one, transaction
from sync_merge import build_package, merge_package
from excel_io import (
    allowed_file,
    build_template,
    parse_workbook,
    remove_file,
    save_upload,
)
from services import (
    class_average_rates,
    class_honors,
    class_matrix,
    class_remark_distribution,
    class_trend_data,
    class_students,
    date_str,
    filter_matrix_subjects,
    get_class,
    get_exam,
    get_subject,
    get_subjects,
    get_student,
    latest_exam,
    list_exams_desc,
    major_class_ranking,
    major_summary,
    major_trend_data,
    student_exam_data,
    student_history,
    student_major_data,
    student_trend_data,
    subject_rate_compare,
    subject_rank,
    subject_stats,
    teacher_recent_imports,
    teacher_scope,
    teacher_scopes,
    to_float,
    total_stats,
)

bp = Blueprint("teacher", __name__, url_prefix="/teacher")


@bp.before_request
def require_teacher():
    """访问教师页面前先校验：未登录跳登录页，非教师账号拒绝访问。"""
    if g.user is None:
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] != "teacher":
        abort(403, description="只有教师账号可以访问该页面。")


def _try_auto_sync():
    """手机端：如果配了电脑地址，保存完就在后台静默同步一次（失败不打扰用户）。"""
    if not current_app.config.get("LUOPAN_MOBILE"):
        return
    try:
        from sync_client import auto_sync_async
        auto_sync_async(g.user["id"])
    except Exception:            # noqa: BLE001
        current_app.logger.exception("启动自动同步失败（不影响本次保存）")


def _class_student_count(class_id):
    """统计某班在册（未停用）学生人数。"""
    row = query_one("SELECT COUNT(*) AS n FROM students WHERE class_id = %s AND status = 1", (class_id,))
    return row["n"] if row else 0


def _pick_exam(exam_id=None):
    """选定本次查看的考试：传了编号就按编号查，没传就默认取最新一场，同时返回考试列表。"""
    exams = list_exams_desc()
    if exam_id:
        exam = get_exam(exam_id)
        if not exam:
            abort(404)
        return exam, exams
    return (exams[0] if exams else None), exams


def _get_scope_or_403(class_id):
    """校验当前教师是否有权管理这个班，无权则直接拒绝访问。"""
    scope = teacher_scope(g.user["id"], class_id)
    if not scope:
        abort(403, description="你不负责这个班级，无法查看该班成绩。")
    return scope


@bp.route("/")
def dashboard():
    """教师主页：展示班主任所带班级卡片、任课班级入口和最近的成绩导入记录。"""
    scopes = teacher_scopes(g.user["id"])
    head_scopes = [s for s in scopes.values() if s["is_head"]]
    exam, exams = _pick_exam()
    head_cards = []
    for scope in head_scopes:
        class_row = get_class(scope["class_id"])
        card = {
            "scope": scope,
            "class_row": class_row,
            "student_count": _class_student_count(scope["class_id"]),
            "total": None,
        }
        if exam:
            matrix = class_matrix(scope["class_id"], exam["id"])
            card["total"] = total_stats(matrix)
        head_cards.append(card)

    # 班主任也可能兼任本班某科，任课列表要包含“班主任 + 任课”的情况
    teaching_scopes = [s for s in scopes.values() if s["subjects"]]
    return render_template(
        "teacher/dashboard.html",
        head_cards=head_cards,
        teaching_scopes=teaching_scopes,
        exam=exam,
        exams=exams,
        imports=teacher_recent_imports(g.user["id"]),
        class_count=len(scopes),
    )


@bp.route("/classes")
def classes():
    """“我负责的班级”列表页，班主任班级排在前面。"""
    scopes = teacher_scopes(g.user["id"])
    cards = []
    for scope in scopes.values():
        class_row = get_class(scope["class_id"])
        cards.append(
            {
                "scope": scope,
                "class_row": class_row,
                "student_count": _class_student_count(scope["class_id"]),
            }
        )
    cards.sort(key=lambda c: (not c["scope"]["is_head"], c["scope"]["class_name"]))
    return render_template("teacher/classes.html", cards=cards)


# --------------------------------------------------------------------------
# 班级分析
# --------------------------------------------------------------------------
def _distribution_payload(stat):
    """把统计结果里的分数段分布（缺考/未录入/四档人数）提取成统一结构。"""
    data = stat["distribution"]
    return {
        "absent": data["absent"],
        "missing": data["missing"],
        "bands": data["bands"],
        "total": data["total"],
    }


def _chart_payload(scope, matrix, exam_id):
    """汇总班级分析要用的全部图表数据：各科分布、雷达图、排名、趋势、标签与荣誉。"""
    is_head = scope["is_head"]
    visible_ids = [s["id"] for s in matrix["subjects"]]
    stats = [subject_stats(matrix, sid) for sid in visible_ids]
    total = total_stats(matrix) if is_head else None

    distributions = []
    for stat in stats:
        subject = stat["subject"]
        distributions.append(
            {
                "id": f"dist-{subject['id']}",
                "title": f"{subject['name']}（满分 {float(subject['full_score']):g}）",
                "data": _distribution_payload(stat),
            }
        )

    radar = None
    if is_head:
        rates = class_average_rates(matrix)
        radar = {
            "indicators": [s["name"] for s in matrix["subjects"]],
            "series": [{"name": "班级平均得分率", "values": rates["rates"]}],
        }

    ranking = None
    subject_rankings = []
    if is_head:
        complete = sorted(
            [s for s in matrix["students"] if s["complete"]],
            key=lambda s: (s["rank"] or 9999, s["student_no"]),
        )
        ranking = {
            "names": [s["name"] for s in complete],
            "values": [s["total"] for s in complete],
        }
    else:
        for subject in matrix["subjects"]:
            rows = []
            for student in matrix["students"]:
                item = student["scores"].get(subject["id"])
                if item and item["recorded"] and not item["absent"]:
                    rows.append((student["name"], float(item["score"]), student["student_no"]))
            rows.sort(key=lambda item: (-item[1], item[2]))
            subject_rankings.append(
                {
                    "id": f"rank-{subject['id']}",
                    "title": f"{subject['name']}排名",
                    "names": [row[0] for row in rows],
                    "values": [row[1] for row in rows],
                }
            )

    remark_distribution = None
    honors = []
    subject_compare = []
    if is_head:
        remark_distribution = class_remark_distribution(scope["class_id"], exam_id)
        honors = class_honors(scope["class_id"], exam_id)
        subject_compare = subject_rate_compare(matrix)

    trend_data = class_trend_data(scope["class_id"])
    trend = {
        "x": trend_data["x"],
        "dates": trend_data["exam_dates"],
        "series": [
            {"name": s["name"], "data": s["rates"]}
            for s in trend_data["subjects"]
            if s["id"] in visible_ids
        ],
        "y_name": "平均得分率(%)",
        "max": 100,
    }
    total_trend = None
    if is_head:
        total_trend = {
            "x": trend_data["x"],
            "dates": trend_data["exam_dates"],
            "series": [{"name": "总分平均分", "data": trend_data["total_average"]}],
            "y_name": "总分",
        }
    subject_trends = []
    if not is_head:
        for item in trend_data["subjects"]:
            if item["id"] not in visible_ids:
                continue
            subject_trends.append(
                {
                    "id": f"subtrend-{item['id']}",
                    "title": f"{item['name']}平均分趋势",
                    "x": trend_data["x"],
                    "series": [{"name": item["name"], "data": item["averages"]}],
                    "y_name": "平均分",
                }
            )

    return {
        "distributions": distributions,
        "total_distribution": _distribution_payload(total) if is_head else None,
        "radar": radar,
        "ranking": ranking,
        "subject_rankings": subject_rankings,
        "trend": trend,
        "total_trend": total_trend,
        "subject_trends": subject_trends,
        "remark_distribution": remark_distribution,
        "honors": honors,
        "subject_compare": subject_compare,
    }


@bp.route("/classes/<int:class_id>")
def class_detail(class_id):
    """班级详情分析页：班主任看本班全部科目，任课教师只看自己任教的科目。"""
    scope = _get_scope_or_403(class_id)
    class_row = get_class(class_id)
    exam, exams = _pick_exam(request.args.get("exam_id", type=int))
    # 班主任：查看本班全部七科成绩、排名、分布、趋势和雷达图。
    # allow_student_view 只控制学生端，不影响班主任/任课教师的查看权限。
    is_head = scope["is_head"]
    all_subjects = get_subjects()

    if is_head:
        visible_subjects = all_subjects
    else:
        allowed_ids = {s["id"] for s in scope["subjects"]}
        visible_subjects = [s for s in all_subjects if s["id"] in allowed_ids]

    matrix = None
    chart_payload = None
    stats = []
    total = None
    major_name = class_row.get("major") or ""
    major_grade = class_row.get("grade") or ""
    major_info = None
    major_stats = []
    major_ranking = None
    major_trend = None
    class_major_rank = None
    if exam:
        full_matrix = class_matrix(class_id, exam["id"])
        matrix = full_matrix if is_head else filter_matrix_subjects(full_matrix, [s["id"] for s in visible_subjects])
        chart_payload = _chart_payload(scope, matrix, exam["id"])
        stats = [subject_stats(matrix, s["id"]) for s in visible_subjects]
        total = total_stats(matrix) if is_head else None

        if major_name and major_name != "未设置":
            major_info = major_summary(major_name, exam["id"], major_grade)
            major_stats = [
                subject_stats(major_info["matrix"], subject["id"])
                for subject in visible_subjects
            ]
            if is_head or len(visible_subjects) == 1:
                rank_subject = None if is_head else visible_subjects[0]["id"]
                major_ranking = major_class_ranking(
                    major_name, exam["id"], rank_subject, grade=major_grade
                )
                class_major_rank = next(
                    (row["rank"] for row in major_ranking["rows"] if row["class_id"] == class_id),
                    None,
                )
            major_trend = major_trend_data(major_name, major_grade)
            if is_head:
                major_students = {s["id"]: s for s in major_info["matrix"]["students"]}
                for student in matrix["students"]:
                    major_student = major_students.get(student["id"])
                    student["major_rank"] = major_student["rank"] if major_student else None
            else:
                subject_ranks = {
                    subject["id"]: subject_rank(major_info["matrix"], subject["id"])
                    for subject in visible_subjects
                }
                for student in matrix["students"]:
                    student["major_subject_ranks"] = {
                        sid: ranks.get(student["id"]) for sid, ranks in subject_ranks.items()
                    }

    return render_template(
        "teacher/class_detail.html",
        scope=scope,
        class_row=class_row,
        exam=exam,
        exams=exams,
        is_head=is_head,
        subjects=visible_subjects,
        matrix=matrix,
        stats=stats,
        total=total,
        chart_payload=chart_payload,
        student_count=_class_student_count(class_id),
        major_name=major_name,
        major_grade=major_grade,
        major_info=major_info,
        major_stats=major_stats,
        major_ranking=major_ranking,
        major_trend=major_trend,
        class_major_rank=class_major_rank,
    )


@bp.route("/classes/<int:class_id>/permission", methods=["POST"])
def toggle_permission(class_id):
    """切换“是否允许学生在学生端查看本班成绩”的开关。"""
    class_row = get_class(class_id)
    if not class_row:
        abort(404)
    scope = teacher_scope(g.user["id"], class_id)
    if not scope or not scope["is_head"]:
        abort(403)
    new_value = 0 if class_row["allow_student_view"] else 1
    execute("UPDATE classes SET allow_student_view = %s WHERE id = %s", (new_value, class_id))
    flash("已开放班级成绩查看权限" if new_value else "已关闭班级成绩查看权限", "success")
    return redirect(url_for("teacher.class_detail", class_id=class_id, exam_id=request.form.get("exam_id")))


# --------------------------------------------------------------------------
# 成绩导入
# --------------------------------------------------------------------------
def _scope_options():
    """生成教师可选的“班级+科目”下拉选项列表。"""
    groups = []
    for scope in teacher_scopes(g.user["id"]).values():
        items = []
        if scope["is_head"]:
            items.append({"value": f"{scope['class_id']}:all", "label": "全部科目（班主任）"})
        for subject in scope["subjects"]:
            items.append(
                {
                    "value": f"{scope['class_id']}:{subject['id']}",
                    "label": subject["name"],
                }
            )
        if items:
            groups.append({"class_name": scope["class_name"], "options": items})
    return groups


def _parse_scope(raw):
    """解析页面提交上来的班级与科目选择。"""
    try:
        class_id_text, subject_id_text = (raw or "").split(":", 1)
        class_id = int(class_id_text)
        subject_id = None if subject_id_text == "all" else int(subject_id_text)
    except (ValueError, AttributeError):
        return None, None
    return class_id, subject_id


def _scope_permission(class_id, subject_id):
    """判断当前教师对指定班级的指定科目是否有操作权限。"""
    scope = teacher_scope(g.user["id"], class_id)
    if not scope:
        return None
    if subject_id is None:
        return scope if scope["is_head"] else None
    allowed = {s["id"] for s in scope["subjects"]}
    if scope["is_head"] or subject_id in allowed:
        return scope
    return None


@bp.route("/import", methods=["GET"])
def import_page():
    """成绩 Excel 导入的说明与操作入口页。"""
    return render_template(
        "teacher/import.html",
        groups=_scope_options(),
        exams=list_exams_desc(),
    )


@bp.route("/import/template")
def import_template():
    """生成并下载带填写说明的 Excel 成绩导入模板。"""
    class_id, subject_id = _parse_scope(request.args.get("scope", ""))
    if not class_id:
        abort(400, description="请选择班级和科目")
    if not _scope_permission(class_id, subject_id):
        abort(403)
    class_row = get_class(class_id)
    if not class_row:
        abort(404)
    students = class_students(class_id)
    subject = None
    if subject_id is not None:
        subject = get_subject(subject_id)
        if not subject or subject_id not in {s["id"] for s in get_subjects()}:
            abort(404)
    if subject is not None:
        label = f"{class_row['name']}_{subject['name']}"
    else:
        label = f"{class_row['name']}_全部科目"
    stream = build_template(class_row, students, subject)
    return send_file(
        stream,
        as_attachment=True,
        download_name=f"成绩导入模板_{label}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@bp.route("/import/preview", methods=["POST"])
def import_preview():
    """上传 Excel 后先做校验并预览结果，此步不写入数据库。"""
    exam_id = request.form.get("exam_id", type=int)
    scope_raw = request.form.get("scope", "")
    class_id, subject_id = _parse_scope(scope_raw)
    exam = get_exam(exam_id) if exam_id else None
    if not exam:
        flash("请选择考试", "danger")
        return redirect(url_for("teacher.import_page"))
    if not class_id or not _scope_permission(class_id, subject_id):
        flash("没有该班级/科目的成绩录入权限", "danger")
        return redirect(url_for("teacher.import_page"))

    upload = request.files.get("file")
    if not upload or not upload.filename:
        flash("请选择要上传的 Excel 文件", "danger")
        return redirect(url_for("teacher.import_page"))
    if not allowed_file(upload.filename):
        flash("只支持 .xlsx 格式的 Excel 文件", "danger")
        return redirect(url_for("teacher.import_page"))

    old = session.get("pending_import")
    if old:
        remove_file(Path(current_app.config["UPLOAD_FOLDER"]) / f"{old.get('token')}.xlsx")

    token, path, original_name = save_upload(upload, current_app.config["UPLOAD_FOLDER"])
    class_row = get_class(class_id)
    students = class_students(class_id)
    if not students:
        remove_file(path)
        flash("该班还没有学生，请先由教务添加学生", "danger")
        return redirect(url_for("teacher.import_page"))
    subject = get_subject(subject_id) if subject_id is not None else None
    if subject_id is not None and not subject:
        remove_file(path)
        flash("科目不存在", "danger")
        return redirect(url_for("teacher.import_page"))

    with path.open("rb") as handle:
        parsed = parse_workbook(handle, class_row, students, subject)

    session["pending_import"] = {
        "token": token,
        "exam_id": exam_id,
        "class_id": class_id,
        "subject_id": subject_id,
        "filename": original_name,
    }
    return render_template(
        "teacher/import_preview.html",
        exam=exam,
        class_row=class_row,
        subject=subject,
        parsed=parsed,
        token=token,
        scope=scope_raw,
        filename=original_name,
    )


@bp.route("/import/confirm", methods=["POST"])
def import_confirm():
    """预览确认无误后，把成绩正式写入数据库并记录导入日志。"""
    pending = session.get("pending_import") or {}
    token = request.form.get("token", "")
    if not pending or token != pending.get("token"):
        flash("导入会话已过期，请重新上传", "warning")
        return redirect(url_for("teacher.import_page"))

    exam_id = pending["exam_id"]
    class_id = pending["class_id"]
    subject_id = pending["subject_id"]
    exam = get_exam(exam_id)
    if not exam or not _scope_permission(class_id, subject_id):
        flash("没有导入权限或考试已不存在", "danger")
        return redirect(url_for("teacher.import_page"))

    path = Path(current_app.config["UPLOAD_FOLDER"]) / f"{token}.xlsx"
    if not path.exists():
        flash("上传文件已失效，请重新上传", "danger")
        session.pop("pending_import", None)
        return redirect(url_for("teacher.import_page"))

    class_row = get_class(class_id)
    students = class_students(class_id)
    subject = get_subject(subject_id) if subject_id is not None else None
    with path.open("rb") as handle:
        parsed = parse_workbook(handle, class_row, students, subject)

    if parsed["errors"]:
        flash("文件仍有错误，未写入数据库，请修正后重新上传", "danger")
        return redirect(url_for("teacher.import_page"))

    target_subjects = parsed["subjects"]
    rows_to_insert = []
    absent_count = 0
    for row in parsed["rows"]:
        for subject_item in target_subjects:
            item = row["scores"].get(subject_item["id"])
            if item is None:
                continue
            if item["absent"]:
                absent_count += 1
            rows_to_insert.append(
                (
                    exam_id,
                    row["student"]["id"],
                    subject_item["id"],
                    item["score"],
                    1 if item["absent"] else 0,
                    item["remark"][:100] if item["remark"] else None,
                    g.user["id"],
                )
            )

    try:
        with transaction() as cursor:
            if subject_id is None:
                cursor.execute(
                    """DELETE FROM scores WHERE exam_id = %s
                       AND student_id IN (SELECT id FROM students WHERE class_id = %s)""",
                    (exam_id, class_id),
                )
            else:
                cursor.execute(
                    """DELETE FROM scores WHERE exam_id = %s AND subject_id = %s
                       AND student_id IN (SELECT id FROM students WHERE class_id = %s)""",
                    (exam_id, subject_id, class_id),
                )
            if rows_to_insert:
                cursor.executemany(
                    """INSERT INTO scores
                       (exam_id, student_id, subject_id, score, is_absent, remark, updated_by)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    rows_to_insert,
                )
            cursor.execute(
                """INSERT INTO import_logs
                   (teacher_id, exam_id, class_id, subject_id, filename, student_count, absent_count)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (
                    g.user["id"],
                    exam_id,
                    class_id,
                    subject_id,
                    pending.get("filename", "")[:255],
                    len(parsed["rows"]),
                    absent_count,
                ),
            )
    except Exception:
        current_app.logger.exception("成绩导入失败")
        flash("导入失败，数据库已回滚，请稍后重试", "danger")
        return redirect(url_for("teacher.import_page"))

    remove_file(path)
    session.pop("pending_import", None)
    flash(
        f"导入成功：{len(parsed['rows'])} 名学生、{len(rows_to_insert)} 条成绩，缺考 {absent_count} 人次",
        "success",
    )
    return redirect(url_for("teacher.class_detail", class_id=class_id, exam_id=exam_id))


@bp.route("/import/cancel", methods=["POST"])
def import_cancel():
    """放弃本次待确认的导入，清理临时文件。"""
    pending = session.pop("pending_import", None)
    if pending:
        remove_file(Path(current_app.config["UPLOAD_FOLDER"]) / f"{pending.get('token')}.xlsx")
    flash("已取消本次导入", "info")
    return redirect(url_for("teacher.import_page"))


# --------------------------------------------------------------------------
# 单条成绩修改
# --------------------------------------------------------------------------
def _editable_subjects(scope):
    """列出当前教师可以修改成绩的科目。"""
    if scope["is_head"]:
        return get_subjects()
    return get_subjects_for_ids([s["id"] for s in scope["subjects"]])


def get_subjects_for_ids(ids):
    """按一组科目编号批量查出科目信息。"""
    allowed = set(ids)
    return [s for s in get_subjects() if s["id"] in allowed]


@bp.route("/classes/<int:class_id>/scores/<int:student_id>", methods=["GET", "POST"])
def score_edit(class_id, student_id):
    """查看并修改某个学生某班的单科成绩（GET 显示表单，POST 保存）。"""
    scope = _get_scope_or_403(class_id)
    student = get_student(student_id)
    if not student or student["class_id"] != class_id:
        abort(404)
    exam, exams = _pick_exam(request.values.get("exam_id", type=int))
    if not exam:
        flash("还没有考试，无法录入成绩", "warning")
        return redirect(url_for("teacher.class_detail", class_id=class_id))

    edit_subjects = _editable_subjects(scope)
    if not edit_subjects:
        abort(403, description="你在该班没有任教学科，不能修改成绩。")

    matrix = None
    entries = []
    if request.method == "POST":
        errors = []
        submitted = []
        for subject in edit_subjects:
            sid = subject["id"]
            absent = bool(request.form.get(f"absent_{sid}"))
            raw = request.form.get(f"score_{sid}", "").strip()
            remark = request.form.get(f"remark_{sid}", "").strip()[:100]
            base_version_raw = request.form.get(f"version_{sid}", "").strip()
            try:
                base_version = int(base_version_raw) if base_version_raw else 0
            except ValueError:
                base_version = 0
            full = float(subject["full_score"])
            score = None
            if absent:
                remark = remark or "缺考"
            else:
                if not raw:
                    errors.append(f"{subject['name']}：请填写成绩，或勾选缺考")
                    score = None
                else:
                    try:
                        score = Decimal(raw).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
                    except (InvalidOperation, ValueError):
                        errors.append(f"{subject['name']}：成绩必须是数字")
                        score = None
                    else:
                        if score < 0 or score > Decimal(str(full)):
                            errors.append(f"{subject['name']}：成绩必须在 0~{full:g} 之间")
            submitted.append(
                {
                    "subject": subject,
                    "score": raw,
                    "absent": absent,
                    "remark": remark,
                    "version": base_version,
                    "error": None,
                }
            )
        if errors:
            for error in errors:
                flash(error, "danger")
            entries = submitted
        else:
            conflicts = []
            saved = 0
            try:
                with transaction() as cursor:
                    for item in submitted:
                        sid = item["subject"]["id"]
                        name = item["subject"]["name"]
                        base_version = item.get("version", 0)
                        new_score = (
                            None
                            if item["absent"]
                            else float(Decimal(item["score"]).quantize(Decimal("0.1")))
                        )
                        new_absent = 1 if item["absent"] else 0
                        new_remark = item["remark"] or None

                        # 第一步：带着“我打开页面时看到的版本号”去做条件更新（CAS）。
                        # 版本号对得上才写，对不上说明这一格在我提交前已经被别人改过了。
                        cursor.execute(
                            """UPDATE scores
                               SET score = %s, is_absent = %s, remark = %s,
                                   updated_by = %s, version = version + 1
                               WHERE exam_id = %s AND student_id = %s
                                 AND subject_id = %s AND version = %s""",
                            (
                                new_score,
                                new_absent,
                                new_remark,
                                g.user["id"],
                                exam["id"],
                                student_id,
                                sid,
                                base_version,
                            ),
                        )
                        if cursor.rowcount == 1:
                            saved += 1
                            continue

                        # 第二步：更新 0 行，分两种情况——本来就没这条记录 / 被别人抢先改了
                        cursor.execute(
                            """SELECT s.score, s.is_absent, s.remark, s.version,
                                      u.real_name AS editor
                               FROM scores s
                               LEFT JOIN users u ON u.id = s.updated_by
                               WHERE s.exam_id = %s AND s.student_id = %s AND s.subject_id = %s""",
                            (exam["id"], student_id, sid),
                        )
                        current = cursor.fetchone()
                        if current is None:
                            if base_version != 0:
                                conflicts.append(f"{name}：这条成绩已被他人删除，本次未保存")
                                continue
                            cursor.execute(
                                """INSERT INTO scores
                                   (exam_id, student_id, subject_id, score, is_absent, remark, updated_by, version)
                                   VALUES (%s, %s, %s, %s, %s, %s, %s, 1)""",
                                (
                                    exam["id"],
                                    student_id,
                                    sid,
                                    new_score,
                                    new_absent,
                                    new_remark,
                                    g.user["id"],
                                ),
                            )
                            saved += 1
                            continue

                        if current["is_absent"]:
                            shown = "缺考"
                        elif current["score"] is None:
                            shown = "空"
                        else:
                            shown = f"{float(current['score']):.1f} 分"
                        editor = current["editor"] or "其他教师"
                        conflicts.append(
                            f"{name}：该成绩在你提交前已被{editor}修改（现值 {shown}），本次未保存，请刷新页面确认后再改"
                        )
            except Exception:
                current_app.logger.exception("保存成绩失败")
                flash("保存失败，请稍后重试", "danger")
            else:
                if saved:
                    flash(f"已保存 {student['real_name']} 的{exam['name']}成绩（{saved} 科）", "success")
                    _try_auto_sync()
                for message in conflicts:
                    flash(message, "warning")
                return redirect(
                    url_for(
                        "teacher.student_detail",
                        class_id=class_id,
                        student_id=student_id,
                        exam_id=exam["id"],
                    )
                )
    else:
        matrix = class_matrix(class_id, exam["id"])
        row = next((s for s in matrix["students"] if s["id"] == student_id), None)
        if row is None:
            abort(404)
        # 取每科的当前版本号，随表单一起提交回去，用于保存时的乐观锁校验
        versions = {
            r["subject_id"]: r["version"]
            for r in query_all(
                "SELECT subject_id, version FROM scores WHERE exam_id = %s AND student_id = %s",
                (exam["id"], student_id),
            )
        }
        for subject in edit_subjects:
            item = row["scores"][subject["id"]]
            entries.append(
                {
                    "subject": subject,
                    "score": "" if item["score"] is None else f"{item['score']:.1f}",
                    "absent": item["absent"],
                    "remark": item["remark"],
                    "version": versions.get(subject["id"], 0),
                    "error": None,
                }
            )

    return render_template(
        "teacher/score_edit.html",
        class_row=get_class(class_id),
        student=student,
        exam=exam,
        exams=exams,
        entries=entries,
    )


# --------------------------------------------------------------------------
# 学生个人分析
# --------------------------------------------------------------------------
@bp.route("/classes/<int:class_id>/students/<int:student_id>")
def student_detail(class_id, student_id):
    """查看某个学生在本班的个人成绩详情页。"""
    scope = _get_scope_or_403(class_id)
    class_row = get_class(class_id)
    student = get_student(student_id)
    if not student or student["class_id"] != class_id:
        abort(404)
    exam, exams = _pick_exam(request.args.get("exam_id", type=int))
    is_head = scope["is_head"]
    visible_subjects = _editable_subjects(scope)
    visible_ids = {s["id"] for s in visible_subjects}
    major = class_row.get("major") or student.get("major") or ""
    major_grade = class_row.get("grade") or student.get("grade") or ""
    baseline = request.args.get("baseline") == "major"

    data = None
    major_data = None
    major_rank = None
    if exam:
        full_data = student_exam_data(student_id, exam["id"], class_id)
        if full_data is None:
            abort(404)
        if is_head:
            data = full_data
        else:
            filtered_matrix = filter_matrix_subjects(full_data["matrix"], visible_ids)
            student_row = next(
                (s for s in filtered_matrix["students"] if s["id"] == student_id), None
            )
            data = {
                "matrix": filtered_matrix,
                "student": student_row,
                "stats": {sid: stat for sid, stat in full_data["stats"].items() if sid in visible_ids},
                "total": None,
                "class_rates": full_data["class_rates"],
            }
        if major and major != "未设置":
            major_full = student_major_data(student_id, exam["id"], major, major_grade)
            if major_full:
                if is_head:
                    major_data = major_full
                    major_rank = major_full["student"]["rank"]
                else:
                    major_matrix_data = filter_matrix_subjects(major_full["matrix"], visible_ids)
                    major_student = next(
                        (s for s in major_matrix_data["students"] if s["id"] == student_id),
                        None,
                    )
                    major_data = {
                        "matrix": major_matrix_data,
                        "student": major_student,
                        "stats": {
                            sid: stat
                            for sid, stat in major_full["stats"].items()
                            if sid in visible_ids
                        },
                        "total": None,
                    }
                    if len(visible_subjects) == 1:
                        major_rank = subject_rank(
                            major_matrix_data, visible_subjects[0]["id"]
                        ).get(student_id)
    if baseline and not major_data:
        baseline = False

    active_stats = major_data["stats"] if baseline else (data["stats"] if data else {})
    active_total = major_data["total"] if baseline else (data["total"] if data else None)
    baseline_label = "本年级专业平均" if baseline else "班级平均"
    rank_label = "本年级专业排名" if is_head else "本年级专业单科排名"

    history = []
    for item in student_history(student_id, class_id, major=major or None, grade=major_grade):
        item = dict(item)
        if not is_head:
            item["student"] = dict(item["student"])
            item["student"]["scores"] = {
                sid: value for sid, value in item["student"]["scores"].items() if sid in visible_ids
            }
        history.append(item)

    chart_payload = None
    if data:
        own_rates = []
        compare_rates = []
        indicators = []
        for subject in visible_subjects:
            stat = active_stats.get(subject["id"]) or subject_stats(data["matrix"], subject["id"])
            indicators.append(subject["name"])
            item = data["student"]["scores"].get(subject["id"]) if data["student"] else None
            if item and item["recorded"] and not item["absent"]:
                own_rates.append(round(float(item["score"]) / float(subject["full_score"]) * 100, 1))
            else:
                own_rates.append(0)
            compare_rates.append(round((stat["average"] or 0) / float(subject["full_score"]) * 100, 1))
        trend_data = student_trend_data(student_id, class_id, major=major or None, grade=major_grade)
        trend_subjects = [s for s in trend_data["subjects"] if s["id"] in visible_ids]
        if baseline:
            for subject in trend_subjects:
                subject["average"] = subject.get("major_average") or []
            if trend_data["total"]:
                trend_data["total"]["average"] = trend_data["total"].get("major_average") or []
        chart_payload = {
            "radar": {
                "indicators": indicators,
                "series": [
                    {"name": student["real_name"], "values": own_rates},
                    {"name": baseline_label, "values": compare_rates},
                ],
            },
            "trend": {
                "x": trend_data["x"],
                "dates": trend_data["exam_dates"],
                "subjects": trend_subjects,
                "total": trend_data["total"] if is_head else None,
            },
            "is_head": is_head,
            "baseline": "major" if baseline else "class",
        }

    # 该生这场考试的学情评语（可能为空：班主任还没点过“AI 生成评语”）
    # 关注 review_status：待审批的草稿只在教师端可见，学生端看不到
    remark = None
    if exam:
        remark = query_one(
            "SELECT tag, comment, review_status, reviewed_at FROM student_remarks"
            " WHERE student_id = %s AND exam_id = %s",
            (student_id, exam["id"]),
        )

    return render_template(
        "teacher/student_detail.html",
        scope=scope,
        class_row=class_row,
        student=student,
        exam=exam,
        exams=exams,
        data=data,
        history=history,
        subjects=visible_subjects,
        is_head=is_head,
        chart_payload=chart_payload,
        stats=active_stats,
        total=active_total,
        baseline="major" if baseline else "class",
        baseline_label=baseline_label,
        major_name=major,
        major_grade=major_grade,
        major_data=major_data,
        major_rank=major_rank,
        rank_label=rank_label,
        remark=remark,
    )


# --------------------------------------------------------------------------
# AI 学情评语：生成 -> 写 student_remarks -> 学生详情页展示 -> 班级环形图联动
# --------------------------------------------------------------------------
@bp.post("/classes/<int:class_id>/students/<int:student_id>/comment")
def generate_student_comment(class_id, student_id):
    """班主任点“AI 生成评语”：算标签、出评语、落库（同生同考覆盖）。"""
    # 1. 权限：必须是这个班的班主任（任课教师 403）
    scope = _get_scope_or_403(class_id)
    if not scope["is_head"]:
        abort(403, description="只有班主任可以填写学情评语。")

    # 2. 选定考试：_pick_exam 只收一个参数，且返回 (exam, exams) 二元组
    exam, _exams = _pick_exam(request.values.get("exam_id", type=int))
    back = dict(class_id=class_id, student_id=student_id)
    if not exam:
        flash("暂无考试，无法生成评语。", "warning")
        return redirect(url_for("teacher.student_detail", **back))

    exam_id = exam["id"]
    back["exam_id"] = exam_id
    if request.values.get("baseline") == "major":
        back["baseline"] = "major"

    # 3. 取数：student_exam_data 必须带 class_id；student_history 也必须带
    class_row = get_class(class_id)
    data = student_exam_data(student_id, exam_id, class_id)
    if not data:
        flash("该生这场考试暂无成绩，无法生成评语。", "warning")
        return redirect(url_for("teacher.student_detail", **back))

    history = student_history(
        student_id,
        class_id,
        major=(class_row or {}).get("major") or None,
        grade=(class_row or {}).get("grade"),
    )

    # 4. 生成摘要 -> 评语 -> 标签
    #    顺手取“上一条评语”，让模型避免重复表述（提示词里的 {last_comment}）
    last_row = query_one(
        "SELECT r.comment FROM student_remarks r JOIN exams e ON e.id = r.exam_id"
        " WHERE r.student_id = %s AND r.exam_id <> %s"
        " ORDER BY e.exam_date DESC, e.id DESC LIMIT 1",
        (student_id, exam_id),
    )
    summary = build_summary(
        data,
        history,
        exam_name=exam.get("name", ""),
        context={"last_comment": (last_row or {}).get("comment")},
    )
    text, source = generate_comment(summary)
    tag = pick_tag(summary)

    # 5. 落库：(student_id, exam_id) 唯一，重复点就是覆盖，环形图不会重复计数
    #    每次生成都回到「待审批」，必须班主任点“通过并发布”学生才看得到
    execute(
        "INSERT INTO student_remarks (student_id, exam_id, teacher_id, tag, comment, review_status)"
        " VALUES (%s, %s, %s, %s, %s, '待审批')"
        " ON DUPLICATE KEY UPDATE teacher_id = VALUES(teacher_id),"
        " tag = VALUES(tag), comment = VALUES(comment),"
        " review_status = '待审批', reviewed_by = NULL, reviewed_at = NULL",
        (student_id, exam_id, g.user["id"], tag, text[:255]),
    )

    label = "在线模型" if source == "llm" else "规则引擎"
    reason = summary.get("sanity_reason")
    if reason:
        flash("在线模型的输出与成绩数据对不上（%s），已自动改用本地规则引擎生成。"
              "评语草稿已生成（标签：%s），请核对后点「通过并发布」学生才可见。"
              % (reason, tag), "warning")
    else:
        flash("评语草稿已生成（来源：%s，标签：%s），请核对无误后点「通过并发布」学生才可见。"
              % (label, tag), "warning")
    _try_auto_sync()
    return redirect(url_for("teacher.student_detail", **back))


@bp.post("/classes/<int:class_id>/students/<int:student_id>/comment/approve")
def approve_student_comment(class_id, student_id):
    """班主任审批：把草稿标记为“已通过”，学生端和环形图才开始统计。"""
    scope = _get_scope_or_403(class_id)
    if not scope["is_head"]:
        abort(403, description="只有班主任可以审批学情评语。")

    exam, _exams = _pick_exam(request.values.get("exam_id", type=int))
    back = dict(class_id=class_id, student_id=student_id)
    if not exam:
        flash("暂无考试，无法审批。", "warning")
        return redirect(url_for("teacher.student_detail", **back))
    back["exam_id"] = exam["id"]
    if request.values.get("baseline") == "major":
        back["baseline"] = "major"

    row = query_one(
        "SELECT id, review_status FROM student_remarks WHERE student_id = %s AND exam_id = %s",
        (student_id, exam["id"]),
    )
    if not row:
        flash("没有可审批的评语草稿。", "warning")
        return redirect(url_for("teacher.student_detail", **back))
    if row["review_status"] == "已通过":
        flash("这条评语已经是已通过状态，无需重复审批。", "info")
        return redirect(url_for("teacher.student_detail", **back))

    execute(
        "UPDATE student_remarks SET review_status = '已通过', reviewed_by = %s, reviewed_at = NOW()"
        " WHERE student_id = %s AND exam_id = %s",
        (g.user["id"], student_id, exam["id"]),
    )
    flash("已通过审批，学生端现在可以看到这条评语。", "success")
    return redirect(url_for("teacher.student_detail", **back))


@bp.post("/classes/<int:class_id>/students/<int:student_id>/comment/revoke")
def revoke_student_comment(class_id, student_id):
    """班主任作废：删掉这条评语（草稿不满意就作废重写，学生端永远看不到）。"""
    scope = _get_scope_or_403(class_id)
    if not scope["is_head"]:
        abort(403, description="只有班主任可以作废学情评语。")

    exam, _exams = _pick_exam(request.values.get("exam_id", type=int))
    back = dict(class_id=class_id, student_id=student_id)
    if not exam:
        flash("暂无考试，无法作废。", "warning")
        return redirect(url_for("teacher.student_detail", **back))
    back["exam_id"] = exam["id"]
    if request.values.get("baseline") == "major":
        back["baseline"] = "major"

    execute(
        "DELETE FROM student_remarks WHERE student_id = %s AND exam_id = %s",
        (student_id, exam["id"]),
    )
    flash("已作废这条评语，可重新生成。", "info")
    return redirect(url_for("teacher.student_detail", **back))


# --------------------------------------------------------------------------
# 数据同步：导出/导入数据包（手动回传） + 局域网自动同步的配置页
#   合并规则见 sync_merge.py；这里只负责页面与文件下发，避免两套逻辑走偏。
# --------------------------------------------------------------------------

def _lan_address():
    """猜出本机在局域网里的 IPv4 地址，显示给用户抄到手机的「连接电脑」里。

    做法：开一个 UDP socket 假装往公网发一个包（不会真的发出去），
    操作系统会选好一张网卡，这时就能读到本机在那张网卡上的地址。
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(1)
        sock.connect(("8.8.8.8", 80))
        addr = sock.getsockname()[0]
        sock.close()
        return addr
    except Exception:               # noqa: BLE001
        return "127.0.0.1"


@bp.route("/sync")
def sync_page():
    """数据同步页：手动导出/导入数据包 + 局域网自动同步的连接信息。"""
    port = current_app.config.get("SYNC_PORT") or 5000
    return render_template(
        "teacher/sync.html",
        result=None,
        lan_host=_lan_address(),
        lan_port=port,
        sync_token=current_app.config.get("SYNC_TOKEN") or "",
        is_mobile=bool(current_app.config.get("LUOPAN_MOBILE")),
        peer=request.args.get("peer", ""),
    )


@bp.route("/export-sync")
def export_sync():
    """把本机成绩和评语打成 JSON 数据包（手机端用它把改动带回电脑）。"""
    payload = build_package(
        query_all,
        source="mobile" if current_app.config.get("LUOPAN_MOBILE") else "desktop",
    )
    body = json.dumps(payload, ensure_ascii=False, indent=1)
    stamp = datetime.now().strftime("%m%d-%H%M")
    return current_app.response_class(
        body,
        mimetype="application/json",
        headers={"Content-Disposition": f'attachment; filename="luopan-sync-{stamp}.json"'},
    )


@bp.route("/import-sync", methods=["POST"])
def import_sync():
    """上传另一端（手机/电脑）导出的数据包，按版本号合并进本机数据库。"""
    upload = request.files.get("package")
    if not upload or not upload.filename:
        flash("请先选择数据包文件（luopan-sync-xxxx.json）", "danger")
        return redirect(url_for("teacher.sync_page"))
    try:
        payload = json.loads(upload.read().decode("utf-8"))
        result = merge_package(payload, g.user["id"], query_all, transaction)
    except Exception:                # noqa: BLE001
        current_app.logger.exception("导入数据包失败")
        flash("数据包读不出来或导入失败，本机数据没有被改动。", "danger")
        return redirect(url_for("teacher.sync_page"))

    if result["total_new"] or result["total_updated"]:
        flash(
            f"导入完成：新增 {result['total_new']} 条、覆盖 {result['total_updated']} 条、"
            f"跳过 {result['total_skip']} 条（本机更新或内容相同）。", "success"
        )
    else:
        flash(f"没有需要导入的改动：{result['total_skip']} 条与本机一致或本机更新。", "info")
    if result["total_conflict"]:
        flash(f"有 {result['total_conflict']} 条冲突未导入，请看下方清单人工确认。", "warning")

    port = current_app.config.get("SYNC_PORT") or 5000
    return render_template(
        "teacher/sync.html",
        result=result,
        lan_host=_lan_address(),
        lan_port=port,
        sync_token=current_app.config.get("SYNC_TOKEN") or "",
        is_mobile=bool(current_app.config.get("LUOPAN_MOBILE")),
        peer="",
    )


# --------------------------------------------------------------------------
# 手机端专用：连接电脑（局域网自动同步）
# --------------------------------------------------------------------------
@bp.route("/peer", methods=["GET", "POST"])
def peer_settings():
    """手机端「连接电脑」：填电脑 IP / 端口 / 同步口令，保存后可以一键同步。"""
    if not current_app.config.get("LUOPAN_MOBILE"):
        flash("「连接电脑」只在手机端使用；电脑端请用上面的数据包方式。", "info")
        return redirect(url_for("teacher.sync_page"))

    from sync_client import get_last_result, get_peer, save_peer   # 只在手机端导入

    if request.method == "POST":
        host = request.form.get("host", "").strip()
        port = request.form.get("port", "5000").strip()
        token = request.form.get("token", "").strip()
        if not host or not port.isdigit():
            flash("请填写电脑的 IP 和端口（端口一般是 5000）", "danger")
        else:
            save_peer(host, int(port), token)
            flash(f"已保存电脑地址 {host}:{port}，之后每次改成绩会自动同步一次。", "success")
            return redirect(url_for("teacher.peer_settings"))

    return render_template(
        "teacher/peer.html",
        peer=get_peer(),
        last=get_last_result(),
    )


@bp.route("/peer/sync", methods=["POST"])
def peer_sync_now():
    """手机端点「立即同步」：先拉电脑的包合并到本地，再把自己的改动推给电脑。"""
    from sync_client import sync_now

    result = sync_now(manual=True)
    if result.get("ok"):
        flash(result.get("message", "同步完成"), "success")
    else:
        flash(result.get("message", "同步失败"), "danger")
    return redirect(url_for("teacher.peer_settings"))

#====================================================================
# 文件 09：comment_ai.py
# 位置：学情罗盘-离线注释版\app\comment_ai.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# AI 学情评语引擎：把一次考试的成绩数据整理成“摘要”，
# 再据此生成一段中文评语，并给出学情标签（拔尖/稳步/中等/待提升/预警）。
#
# 两个出口：
#   generate_comment(summary) -> (评语正文, 来源, 错误信息)
#   来源为 "llm"（在线模型）或 "rule"（本地规则引擎）。
#   在线模型不可用/超时/未开开关时，自动降级到规则引擎，保证永远有评语。
#
# 说明：本文件与 app.py、services.py、db.py 同级，都在 app 目录下，
# 因此 blueprints/teacher.py 里可以直接 from comment_ai import ...
# ============================================================

"""AI 学情评语：摘要构建、规则引擎、可选在线模型。"""
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

# 学情标签五档的唯一来源：services.py 里定义，与 schema.sql 的 ENUM 完全一致
from services import REMARK_TAGS


def _as_float(value):
    """数据库里分数是 DECIMAL，转成 float 才能被 json 序列化（在线模型必须）。"""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def build_summary(data, history, exam_name="", context=None):
    """把 student_exam_data 的返回值压成给模型/规则引擎看的摘要。

    data 结构：{matrix, student, stats, total, class_rates}
      - stats 是 dict：科目 id -> 该科统计（含 subject 子字典、average 等）
      - student.scores 是 dict：科目 id -> {score, absent, recorded, remark}
      - data["total"] 是总分统计：class_size / average / full_score / count
    history 来自 student_history，每项含 student.total（历史总分）。
    context 可选：{"last_comment": 上一条评语, "major_rank": 专业排名}。
    """
    stats = data.get("stats") or {}
    stu_scores = (data.get("student") or {}).get("scores") or {}
    total = _as_float((data.get("student") or {}).get("total"))

    subjects = []
    for sid, stat in stats.items():
        item = stu_scores.get(sid) or stu_scores.get(str(sid)) or {}
        score = _as_float(item.get("score"))
        subject_row = stat.get("subject") or {}

        if item.get("absent"):
            status = "absent"          # 个人缺考（有记录但标记缺考）
        elif item.get("recorded") is False or score is None:
            status = "missing"         # 未录入
        else:
            status = "ok"

        absent_count = stat.get("absent")
        subjects.append({
            "id": sid,
            "name": subject_row.get("name") or "科目%d" % sid,
            "score": score,
            "class_avg": _as_float(stat.get("average")),   # 班级平均（缺考不计入）
            "absent_count": int(absent_count) if absent_count is not None else None,
            "full_score": _as_float(subject_row.get("full_score")) or _as_float(stat.get("full_score")) or 100.0,
            "status": status,
        })

    trend = []
    for row in (history or [])[-3:]:
        value = (row.get("student") or {}).get("total")
        if isinstance(value, (int, float)):
            trend.append(float(value))

    student = data.get("student") or {}
    totals = data.get("total") or {}
    context = context or {}

    return {
        "exam": exam_name,
        "total": total,
        "complete": bool(student.get("complete")),
        "rank": student.get("rank"),
        "class_size": totals.get("class_size"),
        "class_avg_total": _as_float(totals.get("average")),
        "full_score_total": _as_float(totals.get("full_score")),
        "major_rank": context.get("major_rank"),
        "last_comment": context.get("last_comment"),
        "subjects": subjects,
        "trend": trend,
    }


def subject_text(subjects):
    """把各科压成一行一句，方便模型引用，也方便人眼核对。"""
    lines = []
    for subject in subjects or []:
        name = subject.get("name")
        if subject.get("status") == "absent":
            lines.append("%s 缺考" % name)
            continue
        if subject.get("status") == "missing":
            lines.append("%s 未录入" % name)
            continue
        score = subject.get("score")
        full = subject.get("full_score") or 100
        avg = subject.get("class_avg")
        if avg is None:
            lines.append("%s %s/%s（无班级平均）" % (name, _fmt_num(score), _fmt_num(full)))
        else:
            gap = float(score) - float(avg)
            lines.append("%s %s/%s（班均 %s，%s班均 %s）" % (
                name, _fmt_num(score), _fmt_num(full), _fmt_num(avg),
                "高于" if gap >= 0 else "低于", _fmt_num(abs(gap)),
            ))
    return "；".join(lines)


def _fmt_num(value):
    """分数显示：整数就不带小数点，否则保留一位。"""
    if value is None:
        return "—"
    number = float(value)
    return ("%d" % number) if abs(number - round(number)) < 1e-6 else ("%.1f" % number)


def prompt_mapping(summary):
    """把摘要转成提示词占位符的取值表。"""
    subjects = summary.get("subjects") or []
    absent = [s["name"] for s in subjects if s.get("status") == "absent"]
    missing = [s["name"] for s in subjects if s.get("status") == "missing"]
    rank = summary.get("rank")
    if rank is None:
        rank_text = "未参与（七科未齐）"
    else:
        rank_text = "第 %s 名" % rank

    total = summary.get("total")
    if total is None:
        total_text = "无"
    elif summary.get("complete"):
        total_text = _fmt_num(total)
    else:
        total_text = "%s（七科未齐，非完整总分）" % _fmt_num(total)

    trend = summary.get("trend") or []
    return {
        "exam": summary.get("exam") or "未指定考试",
        "total": total_text,
        "complete": "七科齐全" if summary.get("complete") else "成绩不完整",
        "rank": rank_text,
        "major_rank": summary.get("major_rank") or "无",
        "class_size": summary.get("class_size") or "—",
        "class_avg_total": _fmt_num(summary.get("class_avg_total")),
        "full_score_total": _fmt_num(summary.get("full_score_total")),
        "tag": summary.get("tag") or "无",
        "subjects": subject_text(subjects) or "无",
        "absent": "、".join(absent) if absent else "无",
        "missing": "、".join(missing) if missing else "无",
        "trend": " → ".join(_fmt_num(v) for v in trend) if trend else "无",
        "last_comment": summary.get("last_comment") or "无",
        "status": "；".join("%s %s" % (s["name"], s["status"]) for s in subjects),
    }


def pick_tag(summary):
    """按“得分率差”判学情标签，避免 100/130/120 跨科目混算原始分。

    用每科 (我的分数 - 班级平均) / 该科满分 求差，再取各科平均：
      >= +10% 拔尖 / >= +3% 稳步 / 上下 3% 内 中等 / >= -10% 待提升 / 其余 预警
    没有任何可比科目时返回第 3 档（中等）。
    """
    diffs = []
    for subject in summary.get("subjects") or []:
        if subject.get("status") != "ok":
            continue
        score = subject.get("score")
        avg = subject.get("class_avg")
        full = subject.get("full_score") or 100
        if isinstance(score, (int, float)) and isinstance(avg, (int, float)) and full:
            diffs.append((float(score) - float(avg)) / float(full))

    if not diffs:
        # 没有可比科目：若存在缺考/未录入，说明数据不完整，落到“待提升”提醒关注
        has_gap = any(s.get("status") in ("absent", "missing")
                      for s in summary.get("subjects") or [])
        return REMARK_TAGS[3] if has_gap else REMARK_TAGS[2]

    diff = sum(diffs) / len(diffs)
    if diff >= 0.10:
        return REMARK_TAGS[0]
    if diff >= 0.03:
        return REMARK_TAGS[1]
    if diff >= -0.03:
        return REMARK_TAGS[2]
    if diff >= -0.10:
        return REMARK_TAGS[3]
    return REMARK_TAGS[4]


def rule_comment(summary):
    """本地规则引擎：不联网也能写出结构完整的评语。"""
    parts = []
    ok = [s for s in summary.get("subjects") or []
          if s.get("status") == "ok" and isinstance(s.get("score"), (int, float))]

    if ok:
        best = max(ok, key=lambda x: x["score"])
        weak = min(ok, key=lambda x: x["score"])
        parts.append("本次%s表现较好" % best["name"])

        avg = weak.get("class_avg")
        if isinstance(avg, (int, float)):
            if weak["score"] < avg:
                parts.append("%s低于班级平均，建议加强巩固" % weak["name"])
            else:
                parts.append("%s达到班级平均，继续保持" % weak["name"])

    absent = [s["name"] for s in summary.get("subjects") or [] if s.get("status") == "absent"]
    missing = [s["name"] for s in summary.get("subjects") or [] if s.get("status") == "missing"]
    if absent:
        parts.append("%s缺考，请及时补测" % "、".join(absent))
    if missing:
        parts.append("%s尚未录入，请核对" % "、".join(missing))

    trend = summary.get("trend") or []
    # 一科有效成绩都没有时（全缺考/全未录入），谈总分趋势没有意义，直接跳过
    if ok and len(trend) >= 2:
        if trend[-1] > trend[-2]:
            parts.append("总分较上次有提升")
        elif trend[-1] < trend[-2]:
            parts.append("总分较上次有波动，建议复盘错题")
        else:
            parts.append("总分与上次基本持平")

    if not parts:
        parts.append("本次数据不足，建议结合课堂表现综合观察")
    return ("；".join(parts))[:150] + "。"


# ============================================================
# AI 接入配置
# 存在 app/ai_config.json：跟着项目文件夹走，拷到 U 盘换个盘符也能用；
# 优先于 .env，因为 .env 只在进程启动时读一次，登录页保存后必须立即生效。
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
try:                                   # 与 config.py 保持同一套可写目录规则
    from config import DATA_DIR as _DATA_DIR
    _WRITE_DIR = Path(_DATA_DIR)
except Exception:                      # 极端情况下退回本文件所在目录
    _WRITE_DIR = BASE_DIR
AI_CONFIG_PATH = _WRITE_DIR / "ai_config.json"
AI_PROMPT_PATH = _WRITE_DIR / "ai_prompt.txt"      # 提示词外置，改完立即生效，不用重启
_PROMPT_TEMPLATE_PATH = BASE_DIR / "ai_prompt.txt"  # APK 里只读目录中的默认模板

DEFAULT_PROMPT = """[system]
你是中职学校班主任助手，只根据给定数据写学情评语。
硬性约束：
1. 只能引用下面出现的事实，不推算、不杜撰任何数字；缺考、未录入就照实写。
2. 60 到 80 个汉字，一到两句；不用 Markdown、不用引号、不加“评语：”之类前缀。
3. 结构：先肯定一科表现，再指出最需要改进的一科（与班级平均对比），
   最后给一条具体可执行的学习建议。
4. 不评价性格、家庭、外貌；不使用行政处罚式措辞。

[user]
考试：{exam}
总分：{total}｜班级人数 {class_size}｜班级平均 {class_avg_total}｜班级排名 {rank}
学情判档：{tag}
各科：{subjects}
缺考：{absent}
未录入：{missing}
最近三次总分：{trend}
上一条评语（避免重复表述）：{last_comment}
"""

# 常见服务商预设：登录页选服务商就自动带出地址和模型，不用手填
PROVIDERS = {
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com/chat/completions",
        "model": "deepseek-chat",
    },
    "ark": {
        "label": "火山方舟（豆包）",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
        "model": "",
    },
    "custom": {
        "label": "自定义（OpenAI 兼容）",
        "base_url": "",
        "model": "",
    },
}

DEFAULT_BASE_URL = PROVIDERS["deepseek"]["base_url"]
DEFAULT_MODEL = PROVIDERS["deepseek"]["model"]

PLACEHOLDER_RE = re.compile(r"\{([a-z_]+)\}")


def load_prompt():
    """读 ai_prompt.txt；文件不存在就自动生成一份默认提示词。

    每次调用都重新读文件，所以改完提示词立即生效，不需要重启网站。
    Android 版里提示词在只读的代码目录，第一次运行会复制到可写目录，
    之后改可写目录那份就生效（代码目录那份作为出厂模板）。
    """
    try:
        text = AI_PROMPT_PATH.read_text(encoding="utf-8")
        if text.strip():
            return text
    except (OSError, UnicodeError):
        pass
    template = DEFAULT_PROMPT
    try:
        if _PROMPT_TEMPLATE_PATH != AI_PROMPT_PATH and _PROMPT_TEMPLATE_PATH.exists():
            template = _PROMPT_TEMPLATE_PATH.read_text(encoding="utf-8") or DEFAULT_PROMPT
    except (OSError, UnicodeError):
        template = DEFAULT_PROMPT
    try:
        AI_PROMPT_PATH.parent.mkdir(parents=True, exist_ok=True)
        AI_PROMPT_PATH.write_text(template, encoding="utf-8")
    except OSError:
        pass
    return template


def split_prompt(text):
    """把提示词文件拆成 (system 段, user 段)；没写标记就整份当 user。"""
    system_parts, user_parts, current = [], [], None
    for line in (text or "").splitlines():
        stripped = line.strip()
        if stripped == "[system]":
            current = "system"
            continue
        if stripped == "[user]":
            current = "user"
            continue
        if current == "system":
            system_parts.append(line)
        elif current == "user":
            user_parts.append(line)
    if not system_parts and not user_parts:
        return "", (text or "").strip()
    return "\n".join(system_parts).strip(), "\n".join(user_parts).strip()


def fill_prompt(template, mapping):
    """把 {键} 换成真实内容；未知占位符原样留着，空值显示“无”。"""

    def replace(match):
        key = match.group(1)
        if key not in mapping:
            return match.group(0)
        value = mapping[key]
        if value is None or value == "" or value == []:
            return "无"
        return str(value)

    return PLACEHOLDER_RE.sub(replace, template)


def load_ai_config():
    """读 app/ai_config.json。文件不存在或内容坏了都返回空字典，不抛异常。"""
    try:
        with AI_CONFIG_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_ai_config(config):
    """原子写：先写临时文件再替换，避免 U 盘写一半断电把配置写坏。"""
    payload = dict(config or {})
    temp_path = AI_CONFIG_PATH.with_name(AI_CONFIG_PATH.name + ".tmp")
    with temp_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp_path, AI_CONFIG_PATH)
    return payload


def clear_ai_config():
    """删除配置文件（登录页“清除已保存的 Key”）。"""
    for path in (AI_CONFIG_PATH, AI_CONFIG_PATH.with_name(AI_CONFIG_PATH.name + ".tmp")):
        try:
            path.unlink()
        except FileNotFoundError:
            continue
        except OSError:
            continue


def mask_key(key):
    """只露头尾，日志和页面都不出现完整 Key。"""
    if not key:
        return ""
    if len(key) <= 10:
        return key[:2] + "****"
    return "%s****%s" % (key[:6], key[-4:])


def describe_ai_config():
    """给登录页看的“当前状态”，绝不返回完整 Key。"""
    config = load_ai_config()
    file_key = (config.get("api_key") or "").strip()
    env_key = (os.environ.get("LLM_API_KEY") or "").strip()

    if file_key:
        source = "配置文件"
        key = file_key
    elif env_key:
        source = "环境变量"
        key = env_key
    else:
        return {
            "configured": False,
            "source": "",
            "provider": "",
            "base_url": "",
            "model": "",
            "enabled": False,
            "masked": "",
        }

    provider = config.get("provider") or ("deepseek" if not env_key else "环境变量")
    return {
        "configured": True,
        "source": source,
        "provider": provider,
        "base_url": config.get("base_url") or os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL),
        "model": config.get("model") or os.environ.get("LLM_MODEL", DEFAULT_MODEL),
        "enabled": bool(config.get("enabled", True)) if file_key else os.environ.get("LLM_ENABLED") == "1",
        "masked": mask_key(key),
    }


def resolve_llm_settings():
    """真正调用前取参数：配置文件优先，其次环境变量，都没有就返回 None。"""
    config = load_ai_config()
    api_key = (config.get("api_key") or "").strip() or (os.environ.get("LLM_API_KEY") or "").strip()
    if not api_key:
        return None

    if config.get("api_key"):
        enabled = bool(config.get("enabled", True))
    else:
        enabled = os.environ.get("LLM_ENABLED") == "1"
    if not enabled:
        return None

    return {
        "api_key": api_key,
        "base_url": (config.get("base_url") or os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).strip(),
        "model": (config.get("model") or os.environ.get("LLM_MODEL") or DEFAULT_MODEL).strip(),
    }


class LLMError(Exception):
    """带中文原因和 HTTP 状态码的调用错误，供登录页提示用。"""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.message = message
        self.status = status


def _post_chat(settings, messages, timeout, max_tokens=None, temperature=0.4):
    """向 OpenAI 兼容接口发一次请求，返回解析后的 JSON。失败抛 LLMError。"""
    body = {
        "model": settings["model"],
        "messages": messages,
        "temperature": temperature,
    }
    if max_tokens:
        body["max_tokens"] = max_tokens

    request = urllib.request.Request(
        settings["base_url"],
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer %s" % settings["api_key"],
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = ""
        try:
            detail = error.read().decode("utf-8", "ignore")[:200]
        except Exception:
            detail = ""
        if error.code in (401, 403):
            raise LLMError("Key 无效或没有调用权限（HTTP %s）" % error.code, error.code)
        if error.code == 404:
            raise LLMError("接口地址不对（HTTP 404），请检查接口地址", error.code)
        if error.code in (400, 422):
            raise LLMError("请求被拒绝（HTTP %s），多半是模型名/接入点写错：%s"
                           % (error.code, detail or "无返回信息"), error.code)
        if error.code == 429:
            raise LLMError("调用过于频繁或额度用尽（HTTP 429）", error.code)
        raise LLMError("接口返回 HTTP %s：%s" % (error.code, detail or "无返回信息"), error.code)
    except urllib.error.URLError as error:
        raise LLMError("连不上网络（%s）：可能是断网、防火墙拦截或接口地址不可达"
                       % getattr(error, "reason", error))
    except TimeoutError:
        raise LLMError("连接超时，可能断网或网络太慢")
    except ValueError:
        raise LLMError("接口返回的不是有效 JSON，可能该地址不是 OpenAI 兼容接口")


def verify_key(api_key, base_url, model, timeout=10):
    """拿最小请求验证 Key 是否真的能用。返回 (是否通过, 中文原因)。"""
    api_key = (api_key or "").strip()
    base_url = (base_url or "").strip()
    model = (model or "").strip()

    if not api_key:
        return False, "API Key 不能为空"
    if len(api_key) < 16:
        return False, "API Key 长度明显偏短，请检查是否复制完整"
    if not (base_url.startswith("http://") or base_url.startswith("https://")):
        return False, "接口地址必须以 http:// 或 https:// 开头"
    if not model:
        return False, "模型名不能为空（火山方舟要填接入点 ep- 开头的那串）"

    settings = {"api_key": api_key, "base_url": base_url, "model": model}
    try:
        payload = _post_chat(
            settings,
            [{"role": "user", "content": "回复两个字：可用"}],
            timeout=timeout,
            max_tokens=16,
        )
    except LLMError as error:
        return False, error.message

    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return False, "接口返回格式与 OpenAI 兼容格式不一致（缺少 choices[0].message.content）"

    if not str(content).strip():
        return False, "接口连通但返回内容为空"
    return True, "连通，模型已返回响应"


def call_llm(summary):
    """可选：调用在线大模型。没配置/调用失败返回 None（上层自动降级）。

    提示词不在代码里，而是读 app/ai_prompt.txt：改文件立即生效，无需重启。
    文件分 [system] / [user] 两段，用 {占位符} 注入本次成绩事实。
    """
    settings = resolve_llm_settings()
    if not settings:
        return None

    mapping = prompt_mapping(summary)
    system_text, user_text = split_prompt(load_prompt())
    messages = []
    if system_text:
        messages.append({"role": "system", "content": fill_prompt(system_text, mapping)})
    messages.append({"role": "user", "content": fill_prompt(user_text, mapping)})

    try:
        payload = _post_chat(
            settings,
            messages,
            timeout=12,
            max_tokens=200,
            temperature=0.3,
        )
        text = (payload["choices"][0]["message"]["content"] or "").strip()
        return text[:200] if text else None
    except Exception:                              # 网络/鉴权/格式任何问题都降级
        return None


def render_prompt(summary):
    """调试用：返回真正会发出去的两段提示词，方便人工核对。"""
    if not summary.get("tag"):                     # 与真正调用保持一致的判档
        summary["tag"] = pick_tag(summary)
    mapping = prompt_mapping(summary)
    system_text, user_text = split_prompt(load_prompt())
    return fill_prompt(system_text, mapping), fill_prompt(user_text, mapping)


def _clauses(text):
    """把评语切成小句：中文断句符号都当作分隔（含顿号，方便“数学与专业课二”同句共评）。"""
    pieces = []
    buffer = ""
    for char in text or "":
        if char in "。；;，,、！？!?\n":
            if buffer.strip():
                pieces.append(buffer.strip())
            buffer = ""
        else:
            buffer += char
    if buffer.strip():
        pieces.append(buffer.strip())
    return pieces


def sanity_check(text, summary):
    """核对模型输出是否和真实数据一致；不一致就不采用（返回 (是否通过, 原因)）。

    按“分句”判断褒贬：一句话里的褒贬词只作用于这句话里出现的科目，
    避免“语文表现较好；数学低于班均”这种一褒一贬的句子互相串味。

    三条硬规矩：
      1. 一个有效科都没有（全缺考/全未录入）时，正文必须写明“缺考/未录入”。
      2. 某科实际低于班级平均，正文却说它表现好/高于班均 -> 不采用。
      3. 某科实际高于班级平均，正文却说它薄弱/低于班均 -> 不采用。
    """
    if not text:
        return False, "模型返回空内容"

    subjects = summary.get("subjects") or []
    ok_subjects = [s for s in subjects
                   if s.get("status") == "ok" and isinstance(s.get("score"), (int, float))]

    # 1. 全缺考/全未录入却一句没提
    if not ok_subjects and "缺考" not in text and "未录入" not in text:
        return False, "该生所有科目均无有效成绩，正文却未提缺考/未录入"

    positive = ("表现较好", "较好", "优秀", "突出", "高于", "领先", "优势", "不错", "进步明显", "扎实")
    negative = ("低于", "薄弱", "偏弱", "不足", "落后", "较差", "需加强", "有待提高", "巩固")

    for clause in _clauses(text):
        mentioned = [s for s in subjects if s.get("name") and s["name"] in clause]
        if not mentioned:
            continue
        is_positive = any(word in clause for word in positive)
        is_negative = any(word in clause for word in negative)
        if is_positive and is_negative:      # 一句里褒贬都有，判不准，跳过这句
            continue
        if not is_positive and not is_negative:
            continue

        for subject in mentioned:
            name = subject["name"]
            status = subject.get("status")
            if status in ("absent", "missing"):
                if is_positive and "缺考" not in clause and "未录入" not in clause:
                    return False, "%s实际缺考/未录入，正文却写成表现好" % name
                continue

            avg = subject.get("class_avg")
            score = subject.get("score")
            if not isinstance(avg, (int, float)) or not isinstance(score, (int, float)):
                continue
            if is_positive and score < avg:
                return False, "%s实际低于班级平均，正文却写成表现好" % name
            if is_negative and score > avg:
                return False, "%s实际高于班级平均，正文却写成薄弱" % name

    return True, ""


def generate_comment(summary):
    """生成评语：优先在线模型，失败或“与数据不符”都降级为规则引擎。返回 (正文, 来源)。"""
    if not summary.get("tag"):                     # 提示词里要用到判档结果
        summary["tag"] = pick_tag(summary)
    text = call_llm(summary)
    if text:
        passed, reason = sanity_check(text, summary)
        if passed:
            return text, "llm"
        # 模型编得跟数据对不上：记下原因，改用规则引擎，绝不让错话进数据库
        summary["sanity_reason"] = reason
    return rule_comment(summary), "rule"

#====================================================================
# 文件 10：config.py
# 位置：学情罗盘-离线注释版\app\config.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是项目的“配置表”。数据库地址、端口、账号密码、上传大小限制、
# 及格线/优秀线等所有“参数”都集中写在这里，程序运行时从这里读参数。
# 配置值优先从项目根目录的 .env 文件读取，这样换电脑时不用改代码。
# ============================================================

import os
from pathlib import Path

# BASE_DIR：本文件所在文件夹（也就是 app 目录）的完整路径，后面用来定位 .env 和上传目录
BASE_DIR = Path(__file__).resolve().parent

# DATA_DIR：可写数据目录。
#   Windows / U 盘上就等于 BASE_DIR（配置文件跟着文件夹走）；
#   Android 版由 App 通过环境变量 LUOPAN_DATA_DIR 指到应用私有目录，
#   因为打包进 APK 的代码目录是只读的，写不了配置文件。
DATA_DIR = Path(os.getenv("LUOPAN_DATA_DIR") or BASE_DIR)


def _load_env_file() -> None:
    """读取项目根目录下的 .env 文件，把里面的“键=值”装进系统环境变量。

    这里自己写了一个最简单的解析器，不依赖第三方库，保证离线也能跑。
    """
    env_path = DATA_DIR / ".env"          # 拼出 .env 文件的完整路径
    if not env_path.exists():             # 如果没有 .env 文件，就直接返回（用下面的默认值）
        return
    # 逐行读取 .env 文件，按换行拆成一行一行
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()           # 去掉行首行尾的空格
        # 跳过空行、以 # 开头的注释行、以及没有等号的无效行
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)   # 只按第一个等号切成“键”和“值”两部分
        key = key.strip()                 # 去掉键两边的空格
        value = value.strip().strip('"').strip("'")  # 去掉值两边的空格和引号
        os.environ.setdefault(key, value) # 放进环境变量（如果环境里已有同名项就不覆盖）


# 本文件被导入时立刻执行一次，把 .env 里的配置读进环境变量
_load_env_file()


class Config:
    """集中存放所有配置项，程序通过 Config.配置名 来读取。"""

    # ---- Flask 网站相关设置 ----
    SECRET_KEY = os.getenv("SECRET_KEY", "")         # 会话加密密钥，给登录状态签名，防止被伪造
    SESSION_COOKIE_HTTPONLY = True                   # 禁止网页 JS 读取登录 Cookie，防篡改
    SESSION_COOKIE_SAMESITE = "Lax"                  # 限制 Cookie 跨站发送，提高安全性
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 上传文件最大 8MB（超过就拒绝）

    # ---- MySQL 数据库连接设置 ----
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")      # 数据库地址，本机就是 127.0.0.1
    DB_PORT = int(os.getenv("DB_PORT", "3306"))      # 数据库端口，MySQL 默认是 3306
    DB_USER = os.getenv("DB_USER", "root")           # 数据库登录账号
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")       # 数据库登录密码
    DB_NAME = os.getenv("DB_NAME", "xueqing_luopan") # 要连接的数据库名字
    DB_CHARSET = "utf8mb4"                           # 字符集，支持中文和 emoji

    # ---- 局域网自动同步（手机连同一 WiFi 时直接和电脑对数据） ----
    SYNC_TOKEN = os.getenv("SYNC_TOKEN", "")   # 同步口令：手机要填这个才能推/拉数据
    SYNC_PORT = int(os.getenv("PORT", "5000"))  # 电脑端监听端口，手机要填同一个

    # ---- 业务规则：及格线 60%，优秀线 80% ----
    PASS_RATE = 0.60       # 得分率达到 60% 算及格
    EXCELLENT_RATE = 0.80  # 得分率达到 80% 算优秀

    # ---- 文件上传设置 ----
    UPLOAD_FOLDER = str(DATA_DIR / "instance" / "uploads")  # 上传文件保存到这个文件夹
    ALLOWED_EXTENSIONS = {"xlsx"}   # 只允许上传 xlsx 格式的成绩表

#====================================================================
# 文件 11：db.py
# 位置：学情罗盘-离线注释版\app\db.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“数据库管家”。所有跟 MySQL 打交道的活儿都从这里走：
# 建立连接、执行查询、拿结果、提交/回滚事务。
# 其他文件不用自己连数据库，直接调用这里的 query_all / query_one / execute 就行。
# ============================================================

from contextlib import contextmanager   # contextmanager：用来把一段代码包装成“可自动收尾”的工具

import pymysql                          # pymysql：Python 连接 MySQL 的库
from flask import current_app, g        # current_app：拿到当前网站配置；g：本次请求的临时储物盒
from pymysql.cursors import DictCursor  # DictCursor：让查询结果按“字段名=值”的字典形式返回


def get_db() -> pymysql.connections.Connection:
    """取得当前这次请求的数据库连接（同一个请求里反复用同一个连接，请求结束自动关闭）。"""
    if "db" not in g:   # 如果本次请求还没建过连接
        cfg = current_app.config   # 从网站配置里读出数据库参数
        # 用参数建立一条到 MySQL 的连接
        g.db = pymysql.connect(
            host=cfg["DB_HOST"],          # 数据库地址
            port=cfg["DB_PORT"],          # 端口
            user=cfg["DB_USER"],          # 账号
            password=cfg["DB_PASSWORD"],  # 密码
            database=cfg["DB_NAME"],      # 数据库名
            charset=cfg["DB_CHARSET"],     # 字符集
            cursorclass=DictCursor,       # 结果用字典形式返回
            autocommit=False,             # 关闭自动提交，由我们手动 commit（方便出错回滚）
        )
    return g.db   # 返回这次请求的连接（没有就新建，有就直接复用）


def close_db(exception=None) -> None:
    """请求结束后关闭数据库连接（由 Flask 自动调用）。"""
    db = g.pop("db", None)   # 从储物盒里取出连接，取到就删掉
    if db is not None:
        db.close()           # 真正关闭连接


def init_app(app) -> None:
    """把“请求结束自动关连接”这件事注册给网站，让 Flask 在每次请求收尾时调用 close_db。"""
    app.teardown_appcontext(close_db)


def query_all(sql: str, params=()):
    """查询多条记录：返回一个列表，里面是每一行数据（查列表、表格时用）。"""
    with get_db().cursor() as cursor:       # 拿到游标（执行 SQL 的工具），用完自动关
        cursor.execute(sql, params)         # 执行 SQL，params 是要填入的参数（防 SQL 注入）
        return cursor.fetchall()            # 取出全部结果行


def query_one(sql: str, params=()):
    """查询单条记录：只返回第一行（查一个账号、一条信息时用），没有结果返回 None。"""
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone()            # 只取第一行


def execute(sql: str, params=(), commit: bool = True) -> int:
    """执行“增、删、改”语句（插入/更新/删除），并自动提交。返回新插入行的编号。"""
    conn = get_db()                         # 取连接
    with conn.cursor() as cursor:
        affected = cursor.execute(sql, params)   # 执行语句，affected 是受影响的行数
        last_id = cursor.lastrowid               # 刚插入那一行的自增编号
    if commit:                              # 默认立即提交（把改动真正写进数据库）
        conn.commit()
    return last_id or affected              # 优先返回新编号，没有就返回受影响行数


def executemany(sql: str, rows, commit: bool = True) -> int:
    """批量执行同一条语句（比如一次插入很多行成绩），返回受影响的行数。"""
    conn = get_db()
    with conn.cursor() as cursor:
        affected = cursor.executemany(sql, rows)  # 用同一套参数模板循环执行多行
    if commit:
        conn.commit()
    return affected


@contextmanager
def transaction():
    """事务工具：把多条 SQL 捆成一捆，全部成功才提交，任何一条出错就整体回滚（撤回到操作前）。

    用法：
        with transaction() as cursor:
            cursor.execute(...)
    """
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            yield cursor        # 把游标交出去，让外面在里面执行 SQL
        conn.commit()           # 没出错：全部提交
    except Exception:
        conn.rollback()         # 出错了：撤销本次已做的所有改动
        raise                   # 再把错误抛出去，让上层知道

#====================================================================
# 文件 12：excel_io.py
# 位置：学情罗盘-离线注释版\app\excel_io.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“Excel 成绩表的管家”，管两件事：
# 1. 生成老师填写用的导入模板（带表头、分数范围校验、填写说明）；
# 2. 解析老师上传的成绩表，逐行校验学号、姓名、分数是否合法，
#    并把结果整理成网站能直接入库的格式。
# ============================================================

"""Excel 模板生成、成绩表解析与校验。"""
import secrets                         # secrets：生成随机文件名 token
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP  # 精确小数、四舍五入
from io import BytesIO                 # BytesIO：在内存里读写文件，方便直接把 Excel 发给浏览器
from pathlib import Path               # Path：拼文件路径

from openpyxl import Workbook, load_workbook                      # Workbook 新建表；load_workbook 读表
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # 表格样式
from openpyxl.worksheet.datavalidation import DataValidation      # 单元格下拉/范围校验

# 下面是表头、说明文字、边框的样式常量（颜色、字号、粗细）
HEADER_FILL = PatternFill("solid", fgColor="1D4ED8")        # 表头蓝底
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)      # 表头白色加粗字
NOTE_FONT = Font(color="475569", size=10)                   # 说明小字灰色
THIN = Side(style="thin", color="D9E2F3")                  # 细线边框颜色
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
# 这些写法都表示“缺考”，解析时统一识别
ABSENT_WORDS = {"缺考", "缺", "未考", "未参加", "未到", "-", "—", "/"}


def allowed_file(filename: str) -> bool:
    """判断上传文件是不是允许的 .xlsx 格式。"""
    return bool(filename) and filename.lower().endswith(".xlsx")


def _cell(row, index):
    """安全地取一行里第 index 列的值；越界或列不存在就返回 None。"""
    if index is None or index >= len(row):
        return None
    return row[index]


def _text(value) -> str:
    """把单元格内容转成去掉空格的字符串；整数浮点（如 85.0）转成整数字符串。"""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _score_decimal(raw):
    """解析一个分数单元格，返回 (分数, 是否缺考, 错误信息)。

    空白或“缺考”类写法按缺考处理；不是数字就返回错误信息。
    """
    if raw is None:
        return None, True, None
    if isinstance(raw, str):
        text = raw.strip()
        if not text:                       # 空白按缺考
            return None, True, None
        if text in ABSENT_WORDS:           # 缺考类写法按缺考
            return None, True, None
        raw = text
    try:
        value = Decimal(str(raw))
    except (InvalidOperation, ValueError):
        return None, False, f"“{raw}”不是有效数字"
    value = value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)  # 保留一位小数
    return float(value), False, None


def build_template(class_row, students, subject=None):
    """生成导入模板 Excel。subject 为 None 时是七科整班模板，否则是单科模板。"""
    wb = Workbook()
    ws = wb.active
    ws.title = "成绩表"

    # 表头：整班是七科，单科只有当前科目
    if subject is None:
        headers = ["学号", "姓名", "语文", "数学", "英语", "专业课一", "专业课二", "基础课一", "基础课二", "备注"]
    else:
        headers = ["学号", "姓名", subject["name"], "备注"]

    ws.append(headers)
    # 给表头这一行上颜色、字体、居中、边框
    for col_index, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_index)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER
    ws.row_dimensions[1].height = 24

    # 把本班学生逐行写进去（学号、姓名已填好，分数留空给老师填）
    for student in students:
        row = [student["student_no"], student["real_name"]]
        if subject is None:
            row.extend([None] * 7)         # 七科留空
        else:
            row.append(None)               # 单科留空
        row.append(None)                   # 备注列留空
        ws.append(row)

    # 设置各列宽度
    widths = [14, 12, 10, 10, 10, 12, 12, 12, 12, 20]
    for index, width in enumerate(widths[: len(headers)], start=1):
        ws.column_dimensions[ws.cell(row=1, column=index).column_letter].width = width
    ws.freeze_panes = "A2"                 # 冻结首行，下滑时表头不动

    # 给分数列加“0~满分”的范围校验，超范围 Excel 会提示
    max_row = max(2, len(students) + 1)
    if subject is None:
        from services import get_subjects
        subjects = get_subjects()
        for offset, item in enumerate(subjects):
            column = 3 + offset
            dv = DataValidation(
                type="decimal",
                operator="between",
                formula1="0",
                formula2=str(float(item["full_score"])),
                allow_blank=True,
                showErrorMessage=True,
                errorTitle="分数超出范围",
                error=f"{item['name']}满分为 {item['full_score']} 分，请填写 0~{item['full_score']} 之间的数字。",
            )
            ws.add_data_validation(dv)
            letter = ws.cell(row=1, column=column).column_letter
            dv.add(f"{letter}2:{letter}{max_row}")
    else:
        dv = DataValidation(
            type="decimal",
            operator="between",
            formula1="0",
            formula2=str(float(subject["full_score"])),
            allow_blank=True,
            showErrorMessage=True,
            errorTitle="分数超出范围",
            error=f"{subject['name']}满分为 {subject['full_score']} 分，请填写 0~{subject['full_score']} 之间的数字。",
        )
        ws.add_data_validation(dv)
        dv.add(f"C2:C{max_row}")

    # 另建一个“填写说明”工作表，写清填写规则
    notes = wb.create_sheet("填写说明")
    notes.column_dimensions["A"].width = 100
    lines = [
        f"学情罗盘 · 成绩导入说明（{class_row['name']}）",
        "",
        "1. 请勿修改“学号”“姓名”和表头，否则无法导入。",
        "2. 成绩保留一位小数，必须在 0 到该科满分之间。",
        "3. 成绩空白，或填写“缺考”“未考”“-”，系统按缺考处理，不计入平均分与及格率。",
        "4. 备注列可填写“病假”“事假”等，缺考时默认写“缺考”。",
        "5. 重复上传会覆盖该班该次考试对应科目的原有成绩。",
        "6. 上传文件必须包含本班全部在读学生，不能多也不能少。",
        "",
    ]
    if subject is None:
        lines.append("七科满分：语文/数学/英语/专业课一/专业课二 100 分，基础课一 130 分，基础课二 120 分。")
    else:
        lines.append(f"本次导入科目：{subject['name']}，满分 {subject['full_score']} 分。")
    for index, line in enumerate(lines, start=1):
        cell = notes.cell(row=index, column=1, value=line)
        cell.font = Font(bold=index == 1, size=13 if index == 1 else 10, color="1E3A8A" if index == 1 else "475569")
        cell.alignment = Alignment(wrap_text=True, vertical="top")

    # 把内存里的 Excel 存成字节流返回（直接发给浏览器下载）
    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream


def parse_workbook(file_stream, class_row, students, subject=None):
    """解析并校验老师上传的成绩表。

    students: 本班学生列表（含 student_no / real_name）
    subject: None 表示整班七科，否则为单科
    返回 {rows, errors, summary, subjects}
    """
    from services import get_subjects

    subjects = get_subjects()
    target_subjects = subjects if subject is None else [subject]
    required = ["学号", "姓名"] + [s["name"] for s in target_subjects]   # 必须有的表头
    optional = ["备注"]

    # 打开 Excel，打不开就返回错误
    try:
        wb = load_workbook(file_stream, read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001
        return {
            "rows": [],
            "errors": [{"row": 0, "message": f"无法读取 Excel 文件：{exc}"}],
            "summary": {},
            "subjects": target_subjects,
        }

    ws = wb[wb.sheetnames[0]] if wb.sheetnames else None
    if ws is None:
        return {
            "rows": [],
            "errors": [{"row": 0, "message": "Excel 中没有工作表"}],
            "summary": {},
            "subjects": target_subjects,
        }

    # 在前 10 行里找到第一个非空行作为表头
    header = None
    header_row_number = 0
    for row_number, row in enumerate(ws.iter_rows(min_row=1, max_row=10, values_only=True), start=1):
        if row and any(_text(v) for v in row):
            header = row
            header_row_number = row_number
            break

    if header is None:
        return {
            "rows": [],
            "errors": [{"row": 0, "message": "未找到表头，请使用系统下载的模板"}],
            "summary": {},
            "subjects": target_subjects,
        }

    # 建立“表头名 → 列号”的对照，并检查重复表头
    header_map = {}
    errors = []
    for index, value in enumerate(header):
        name = _text(value)
        if not name:
            continue
        if name in header_map:
            errors.append({"row": header_row_number, "message": f"表头“{name}”重复出现"})
        header_map[name] = index

    # 兼容旧模板：单科表头写成“成绩”时，映射到当前科目
    if (
        subject is not None
        and subject["name"] not in header_map
        and "成绩" in header_map
    ):
        header_map[subject["name"]] = header_map["成绩"]

    # 检查缺了哪些必需表头
    missing_headers = [name for name in required if name not in header_map]
    if missing_headers:
        errors.append(
            {
                "row": header_row_number,
                "message": "缺少表头：" + "、".join(missing_headers) + "，请使用系统模板",
            }
        )
    if errors:
        return {
            "rows": [],
            "errors": errors,
            "summary": {},
            "subjects": target_subjects,
        }

    student_map = {s["student_no"]: s for s in students}   # 学号 → 学生信息
    parsed_rows = []
    seen_numbers = set()                                    # 记录已出现的学号，查重
    # 从表头下一行开始逐行读
    for row_number, row in enumerate(
        ws.iter_rows(min_row=header_row_number + 1, values_only=True), start=header_row_number + 1
    ):
        if not row or not any(_text(v) for v in row):
            continue

        student_no = _text(_cell(row, header_map["学号"]))
        name = _text(_cell(row, header_map["姓名"]))
        if not student_no:
            errors.append({"row": row_number, "message": "学号为空"})
            continue
        if student_no in seen_numbers:
            errors.append({"row": row_number, "message": f"学号 {student_no} 在文件中重复"})
            continue
        seen_numbers.add(student_no)

        student = student_map.get(student_no)
        if student is None:
            errors.append({"row": row_number, "message": f"学号 {student_no} 不属于本班"})
            continue
        # 姓名和库中不一致也报错
        if name and name != student["real_name"]:
            errors.append(
                {
                    "row": row_number,
                    "message": f"学号 {student_no} 的姓名是“{student['real_name']}”，与文件中“{name}”不一致",
                }
            )
            continue

        remark = _text(_cell(row, header_map.get("备注"))) if "备注" in header_map else ""
        scores = {}
        absent_count = 0
        # 逐科目解析分数、校验范围
        for subject_item in target_subjects:
            raw = _cell(row, header_map[subject_item["name"]])
            value, absent, error = _score_decimal(raw)
            if error:
                errors.append(
                    {
                        "row": row_number,
                        "message": f"{student_no} {student['real_name']} 的{subject_item['name']}：{error}",
                    }
                )
                continue
            if not absent and value is not None:
                full = float(subject_item["full_score"])
                if value < 0 or value > full:
                    errors.append(
                        {
                            "row": row_number,
                            "message": f"{student_no} {student['real_name']} 的{subject_item['name']}得分 {value} 超出 0~{full}",
                        }
                    )
                    continue
            if absent:
                absent_count += 1
            scores[subject_item["id"]] = {
                "score": None if absent else value,
                "absent": absent,
                "remark": (remark or ("缺考" if absent else ""))[:100],
            }
        parsed_rows.append(
            {
                "student": student,
                "student_no": student_no,
                "name": student["real_name"],
                "scores": scores,
                "absent_count": absent_count,
            }
        )

    # 检查是否漏了本班学生
    missing_students = [s for s in students if s["student_no"] not in seen_numbers]
    if missing_students:
        sample = "、".join(
            f"{s['student_no']} {s['real_name']}" for s in missing_students[:10]
        )
        more = "" if len(missing_students) <= 10 else f" 等 {len(missing_students)} 人"
        errors.append(
            {
                "row": 0,
                "message": f"文件缺少本班学生：{sample}{more}，请下载最新模板后重新填写",
            }
        )

    # 汇总统计：人数、应到人数、缺考人数、成绩记录条数
    absent_total = sum(row["absent_count"] for row in parsed_rows)
    summary = {
        "student_count": len(parsed_rows),
        "expected_count": len(students),
        "absent_count": absent_total,
        "record_count": len(parsed_rows) * len(target_subjects),
    }
    wb.close()
    return {
        "rows": parsed_rows,
        "errors": errors,
        "summary": summary,
        "subjects": target_subjects,
    }


def save_upload(file_storage, upload_folder):
    """把上传文件保存成随机文件名，返回 (token, path, original_name)。
    随机名避免重名和直接猜到文件名。"""
    token = secrets.token_hex(16)
    folder = Path(upload_folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{token}.xlsx"
    file_storage.save(path)
    original = (file_storage.filename or "成绩表.xlsx").replace("\\", "/").split("/")[-1]
    original = "".join(ch for ch in original if ch.isprintable())[:200] or "成绩表.xlsx"
    return token, path, original


def remove_file(path):
    """删除临时上传文件，删不掉就忽略（不影响主流程）。"""
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        pass

#====================================================================
# 文件 13：init_db.py
# 位置：学情罗盘-离线注释版\app\init_db.py
#====================================================================

# -*- coding: utf-8 -*-
# ============================================================
# 【本文件是干什么的】
# 这是“建库脚本”。读取 sql/schema.sql（里面是建表语句），在 MySQL 里
# 把十张业务表创建出来。加 --demo 参数时，还会顺便写入演示数据。
# 一般由 ensure_db.py 自动调用，不用手动运行。
# ============================================================

"""初始化数据库结构：python init_db.py [--demo]

--demo 会同时写入 3 个班 40 人 3 次考试的演示数据。
"""
import argparse                       # argparse：解析命令行参数（这里处理 --demo）
import sys                            # sys：退出程序
from pathlib import Path              # Path：拼路径

import pymysql                        # pymysql：连接 MySQL

from config import BASE_DIR, Config   # 导入程序根目录和数据库配置


def split_sql(text):
    """把整个 schema.sql 文本拆成一条一条独立的 SQL 语句。

    做法：先去掉空行和 -- 注释行，再按分号 ; 切成单条语句。
    """
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):   # 跳过空行和注释行
            continue
        lines.append(line)
    statements = []
    # 把保留的行拼回完整文本，再按分号切分
    for chunk in "\n".join(lines).split(";"):
        chunk = chunk.strip()
        if chunk:                     # 跳过切分出来的空段
            statements.append(chunk)
    return statements


def connect_server():
    """建立到 MySQL 的连接（按配置里的账号密码）。"""
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )


def main():
    # 解析命令行：--demo 表示顺便写演示数据
    parser = argparse.ArgumentParser(description="初始化学情罗盘数据库")
    parser.add_argument("--demo", action="store_true", help="写入演示数据")
    args = parser.parse_args()

    # 定位建表脚本 schema.sql
    schema_path = BASE_DIR / "sql" / "schema.sql"
    if not schema_path.exists():
        print(f"找不到建库脚本：{schema_path}")
        return 1

    print(f"连接 MySQL {Config.DB_USER}@{Config.DB_HOST}:{Config.DB_PORT} ...")
    try:
        conn = connect_server()
    except pymysql.err.OperationalError as exc:
        print(f"连接失败：{exc}")
        print("请检查 .env 中的 DB_HOST / DB_PORT / DB_USER / DB_PASSWORD，并确认 MySQL 服务已启动。")
        return 1

    # 把 schema.sql 拆成单条语句并逐条执行
    statements = split_sql(schema_path.read_text(encoding="utf-8"))
    try:
        with conn.cursor() as cursor:
            for index, statement in enumerate(statements, start=1):
                cursor.execute(statement)
                if index % 10 == 0:    # 每 10 条打印一次进度
                    print(f"  已执行 {index}/{len(statements)} 条语句")
        print(f"数据库 {Config.DB_NAME} 初始化完成，共执行 {len(statements)} 条语句。")
    except pymysql.MySQLError as exc:
        print(f"建库失败：{exc}")
        return 1
    finally:
        conn.close()             # 无论成败都关闭连接

    # 如果带了 --demo：调用 seed.py 写入演示数据
    if args.demo:
        print("写入演示数据 ...")
        import seed
        seed.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())

#====================================================================
# 文件 14：run.py
# 位置：学情罗盘-离线注释版\app\run.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是整个网站的“启动开关”。双击启动脚本后，最终就是运行这个文件，
# 由它把 Flask 网站真正跑起来。可以把它理解成汽车的点火钥匙：
# 钥匙一转，车（网站）就发动了。
# 运行方式：python run.py
# ============================================================

import os          # os：操作系统工具，用来读取环境变量（比如端口号、调试开关）
import socket      # socket：网络工具，这里用来“探一探”端口有没有被别人占用
import sys         # sys：系统工具，这里用来在出错时退出程序

from app import app   # 从 app.py 导入已经搭好的网站对象 app（网站的主体都在里面）


def _port_in_use(host: str, port: int) -> bool:
    """检查指定端口是不是已经被占用了（避免重复启动多个网站）。

    参数 host：要检查的地址（本机就是 127.0.0.1）
    参数 port：要检查的端口号（本网站固定是 5000）
    返回：True 表示已被占用，False 表示空闲、可以使用。
    """
    # 打开一个网络套接字（可以理解成“试着拨一下电话，看有没有人接”）
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)                      # 只等 0.5 秒，等不到就判定为没占用
        return sock.connect_ex((host, port)) == 0  # 能连上（返回 0）说明端口已被别人占用


def _lan_ip() -> str:
    """猜一下本机在局域网里的 IP（做法：假装往公网发一个 UDP 包，让系统选好网卡）。"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(1)
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except Exception:                      # noqa: BLE001
        return "127.0.0.1"


if __name__ == "__main__":   # 只有直接运行本文件时才执行下面这段；被别的文件导入时不执行
    # 从环境变量读取地址和端口，没设置就用默认值：本机 127.0.0.1，端口 5000
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))

    # 启动前先检查 5000 端口是否已被占用（比如上一次的网站没关掉）
    if _port_in_use(host, port):
        # 被占用就提示用户并退出，避免起了第二个网站导致页面不更新
        print(f"端口 {port} 已被占用，请先停止已经运行的实例，再重新启动。")
        sys.exit(1)   # 以错误码 1 退出程序

    # 是否开启调试模式（默认关闭；调试模式改代码后会自动刷新，正式演示时一般不开）
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    # 网站启动成功，把访问地址打印到黑色窗口里给用户看
    if host == "0.0.0.0":
        # 绑到 0.0.0.0 是为了让手机能连过来，这时顺便把局域网 IP 也打印出来，方便抄到手机里
        print(f"学情罗盘已启动（手机也能连）：http://127.0.0.1:{port}")
        print(f"手机端请填这台电脑的地址：{_lan_ip()}:{port}（要求同一个 WiFi）")
    else:
        # 只绑本机：普通单机使用，手机连不上（这时可以走“导出/导入数据包”的手动回传）
        print(f"学情罗盘已启动：http://{host}:{port}")
    # 正式启动网站：监听指定地址和端口，等待浏览器来访问
    app.run(host=host, port=port, debug=debug)

#====================================================================
# 文件 15：seed.py
# 位置：学情罗盘-离线注释版\app\seed.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“演示数据生成器”。第一次建库后，由它自动造出一套可以直接演示的
# 假数据：3 个班、每班 40 名学生、3 次考试、7 门科目的成绩，
# 以及学情标签和奖惩荣誉记录。数据是随机但“有规律”的，
# 让图表看起来有高有低、有升有降，方便答辩展示。
# 用法：python seed.py（一般由建库脚本自动调用，不用手动跑）
# ============================================================

"""生成演示数据：3 个班 × 40 名学生 × 3 次考试。

用法：python seed.py
"""
import random                       # random：随机数工具，用来造成绩波动、随机姓名、随机性别
import sys                          # sys：退出程序
from datetime import date           # date：表示考试日期
from decimal import Decimal, ROUND_HALF_UP   # Decimal：精确小数；ROUND_HALF_UP：四舍五入

import pymysql                      # pymysql：连接数据库
from werkzeug.security import generate_password_hash   # 给密码加密成哈希

from config import Config           # 导入数据库配置

random.seed(20261110)               # 固定随机种子：每次生成的数据都一样，便于复现

# 科目表：(科目编号, 英文代号, 中文名称, 满分)
SUBJECTS = [
    (1, "chinese", "语文", 100.0),
    (2, "math", "数学", 100.0),
    (3, "english", "英语", 100.0),
    (4, "major1", "专业课一", 100.0),
    (5, "major2", "专业课二", 100.0),
    (6, "basic1", "基础课一", 130.0),
    (7, "basic2", "基础课二", 120.0),
]
# 把“科目编号 → 满分”单独存成字典，后面算成绩时方便查
SUBJECT_FULL = {sid: full for sid, _, _, full in SUBJECTS}
# 各科基础得分率：拉开档次，弱科明显偏低、强科偏高，便于图表体现差异
BASE_RATE = {1: 0.72, 2: 0.56, 3: 0.65, 4: 0.81, 5: 0.78, 6: 0.70, 7: 0.69}
# 三次考试的整体趋势起伏（先降后升），让历次折线有明显波动
EXAM_TREND = [-0.05, 0.0, 0.05]
# 班际基础因子：三个班基础水平拉开差距（1班偏弱、2班中等、3班偏强）
CLASS_FACTOR = [-0.05, 0.0, 0.05]

# 三个班级的基本信息
CLASSES = [
    {"name": "2024级计算机应用1班", "grade": "2024级", "major": "计算机应用"},
    {"name": "2024级计算机应用2班", "grade": "2024级", "major": "计算机应用"},
    {"name": "2024级计算机应用3班", "grade": "2024级", "major": "计算机应用"},
]

# 老师名单：账号、姓名、所教科目、是否班主任(head)、教哪几个班(teach)
TEACHERS = [
    {"username": "t01", "name": "张伟", "subject_id": 1, "head": 0, "teach": [0]},
    {"username": "t02", "name": "李娜", "subject_id": 2, "head": 1, "teach": [1]},
    {"username": "t03", "name": "王强", "subject_id": 3, "head": 2, "teach": [2]},
    {"username": "t04", "name": "刘洋", "subject_id": 4, "head": None, "teach": [0, 1, 2]},
    {"username": "t05", "name": "陈静", "subject_id": 5, "head": None, "teach": [0, 1, 2]},
    {"username": "t06", "name": "杨帆", "subject_id": 6, "head": None, "teach": [0, 1, 2]},
    {"username": "t07", "name": "赵敏", "subject_id": 7, "head": None, "teach": [0, 1, 2]},
    {"username": "t08", "name": "周涛", "subject_id": 1, "head": None, "teach": [1, 2]},
    {"username": "t09", "name": "吴磊", "subject_id": 2, "head": None, "teach": [0, 2]},
    {"username": "t10", "name": "郑洁", "subject_id": 3, "head": None, "teach": [0, 1]},
]

# 三次考试：名称、日期、学期
EXAMS = [
    {"name": "第一次月考", "date": date(2026, 9, 25), "term": "2026-2027学年第一学期"},
    {"name": "期中考试", "date": date(2026, 10, 23), "term": "2026-2027学年第一学期"},
    {"name": "第二次月考", "date": date(2026, 11, 6), "term": "2026-2027学年第一学期"},
]

# (考试序号, 班级序号, 学生序号) 整场缺考（三科都没来）
WHOLE_ABSENT = {(0, 0, 6), (0, 2, 32), (1, 1, 11), (1, 2, 4), (2, 0, 24)}
# (考试序号, 班级序号, 学生序号, 科目ID) 单科缺考（只缺这一门）
SINGLE_ABSENT = {(2, 1, 17, 2)}


def _connect():
    """按配置建立到数据库的连接。"""
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset="utf8mb4",
        autocommit=False,
    )


def _make_names(count):
    """随机生成 count 个不重复的中文姓名：从百家姓和常用名里两两组合后打乱。"""
    surnames = list(
        "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜"
        "谢邹喻柏水窦章云苏潘葛奚范彭郎鲁韦昌马苗凤花方俞任袁柳鲍史唐费廉岑薛"
    )
    given_names = [
        "子涵", "雨桐", "浩然", "思远", "欣怡", "梓萱", "宇轩", "诗涵", "俊杰", "梦琪",
        "嘉豪", "雅静", "明轩", "佳怡", "天宇", "若曦", "博文", "静怡", "皓轩", "语嫣",
        "志强", "晓彤", "文博", "雨欣", "子豪", "梦瑶", "泽宇", "欣妍", "锦程", "思琪",
        "海涛", "婉婷", "建国", "丽娜", "鹏飞", "慧敏", "文杰", "雪梅", "家豪", "春燕",
        "嘉欣", "志远", "书瑶", "一鸣", "婉清", "浩宇", "可欣", "子墨", "若涵", "睿泽",
        "晨曦", "悦然", "星辰", "语晨", "亦凡", "安然", "沐阳", "清越", "思源", "知远",
    ]
    # 所有“姓+名”两两组合成候选，打乱后取前 count 个
    combos = [surname + given for surname in surnames for given in given_names]
    random.shuffle(combos)
    return combos[:count]


def main():
    # 先连数据库，连不上就提示并退出
    try:
        conn = _connect()
    except pymysql.err.OperationalError as exc:
        print(f"连接数据库失败：{exc}")
        return 1

    try:
        with conn.cursor() as cursor:
            # 暂时关闭外键检查，方便清空旧表
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            # 按依赖顺序逐张清空表（TRUNCATE 会把表清空并重置自增编号）
            for table in [
                "honors",
                "student_remarks",
                "import_logs",
                "scores",
                "teaching_assignments",
                "students",
                "exams",
                "classes",
                "subjects",
                "users",
            ]:
                cursor.execute(f"TRUNCATE TABLE {table}")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")   # 恢复外键检查

            # 写入 7 门科目
            for sid, code, name, full in SUBJECTS:
                cursor.execute(
                    "INSERT INTO subjects (id, code, name, full_score, sort_order) VALUES (%s, %s, %s, %s, %s)",
                    (sid, code, name, full, sid),
                )

            # 写入管理员账号 admin / admin123（密码存加密哈希）
            cursor.execute(
                """INSERT INTO users (username, password_hash, real_name, role)
                   VALUES (%s, %s, %s, 'admin')""",
                ("admin", generate_password_hash("admin123"), "教务处"),
            )
            admin_id = cursor.lastrowid   # 记下管理员的用户编号

            # 写入所有老师账号（密码统一 123456）
            teacher_password = generate_password_hash("123456")
            teacher_ids = {}
            for teacher in TEACHERS:
                cursor.execute(
                    """INSERT INTO users (username, password_hash, real_name, role)
                       VALUES (%s, %s, %s, 'teacher')""",
                    (teacher["username"], teacher_password, teacher["name"]),
                )
                teacher_ids[teacher["username"]] = cursor.lastrowid

            # 写入三个班级，并给每个班指定班主任
            class_ids = []
            for index, class_info in enumerate(CLASSES):
                # 找出这个班对应的班主任老师在 TEACHERS 里的序号
                head_index = next(
                    (t["head"] for t in TEACHERS if t["head"] == index),
                    None,
                )
                head_teacher_id = None
                if head_index is not None:
                    head_username = next(t["username"] for t in TEACHERS if t["head"] == head_index)
                    head_teacher_id = teacher_ids[head_username]
                cursor.execute(
                    """INSERT INTO classes (name, grade, major, head_teacher_id, allow_student_view)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (class_info["name"], class_info["grade"], class_info["major"], head_teacher_id, 0),
                )
                class_ids.append(cursor.lastrowid)

            # 写入“老师-班级-科目”任课安排
            for teacher in TEACHERS:
                for class_index in teacher["teach"]:
                    cursor.execute(
                        """INSERT INTO teaching_assignments (teacher_id, class_id, subject_id)
                           VALUES (%s, %s, %s)""",
                        (teacher_ids[teacher["username"]], class_ids[class_index], teacher["subject_id"]),
                    )

            # 生成 120 个学生姓名（3 班 × 40 人）
            names = _make_names(len(CLASSES) * 40)
            student_password = generate_password_hash("123456")
            class_students = {index: [] for index in range(len(CLASSES))}
            name_index = 0
            # 逐班逐人写入学生账号和学生记录
            for class_index in range(len(CLASSES)):
                for sequence in range(1, 41):
                    # 学号：2024 + 两位班号 + 两位序号，如 20240101
                    student_no = f"2024{class_index + 1:02d}{sequence:02d}"
                    real_name = names[name_index]
                    name_index += 1
                    cursor.execute(
                        """INSERT INTO users (username, password_hash, real_name, role)
                           VALUES (%s, %s, %s, 'student')""",
                        (student_no, student_password, real_name),
                    )
                    user_id = cursor.lastrowid
                    cursor.execute(
                        """INSERT INTO students (user_id, student_no, class_id, gender)
                           VALUES (%s, %s, %s, %s)""",
                        (user_id, student_no, class_ids[class_index], random.choice(["男", "女"])),
                    )
                    class_students[class_index].append(
                        {
                            "id": cursor.lastrowid,
                            "student_no": student_no,
                            "name": real_name,
                        }
                    )

            # 写入三次考试记录
            exam_ids = []
            for exam in EXAMS:
                cursor.execute(
                    """INSERT INTO exams (name, exam_date, term, created_by)
                       VALUES (%s, %s, %s, %s)""",
                    (exam["name"], exam["date"], exam["term"], admin_id),
                )
                exam_ids.append(cursor.lastrowid)

            # 把所有学生汇成一个列表
            all_students = [s for rows in class_students.values() for s in rows]
            # 每个学生一个“总体能力值”（正态随机），决定他整体偏高还是偏低
            abilities = {s["id"]: random.gauss(0, 1.0) for s in all_students}
            # 每个学生每门科目的“单科天赋值”（正态随机），决定偏科
            aptitude = {
                (s["id"], sid): random.gauss(0, 0.70) for s in all_students for sid in SUBJECT_FULL
            }
            # 记录“哪个班的哪门课由哪位老师教”，用于成绩记录署名
            teacher_for = {}
            for teacher in TEACHERS:
                for class_index in teacher["teach"]:
                    teacher_for[(class_index, teacher["subject_id"])] = teacher_ids[teacher["username"]]

            # 逐次考试、逐班、逐人、逐科目计算成绩，攒成一批待插入的行
            score_rows = []
            for exam_index, exam_id in enumerate(exam_ids):
                for class_index, students in class_students.items():
                    for sequence, student in enumerate(students):
                        whole_absent = (exam_index, class_index, sequence) in WHOLE_ABSENT
                        for sid, full in SUBJECT_FULL.items():
                            absent = whole_absent or (exam_index, class_index, sequence, sid) in SINGLE_ABSENT
                            if absent:
                                # 缺考：成绩记为 None，备注“缺考”
                                score_rows.append(
                                    (
                                        exam_id,
                                        student["id"],
                                        sid,
                                        None,
                                        1,
                                        "缺考",
                                        teacher_for.get((class_index, sid), admin_id),
                                    )
                                )
                                continue
                            # 得分率 = 基础率 + 班级因子 + 个人能力 + 单科天赋 + 考试趋势 + 随机抖动
                            rate = (
                                BASE_RATE[sid]
                                + CLASS_FACTOR[class_index]
                                + abilities[student["id"]] * 0.16
                                + aptitude[(student["id"], sid)] * 0.09
                                + EXAM_TREND[exam_index]
                                + random.gauss(0, 0.085)
                            )
                            rate = min(0.995, max(0.08, rate))   # 限制在 8%~99.5% 之间
                            # 得分率 × 满分 = 成绩，保留一位小数并四舍五入
                            score = Decimal(str(rate * full)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
                            score_rows.append(
                                (
                                    exam_id,
                                    student["id"],
                                    sid,
                                    float(score),
                                    0,
                                    None,
                                    teacher_for.get((class_index, sid), admin_id),
                                )
                            )

            # 批量把所有成绩写入 scores 表
            cursor.executemany(
                """INSERT INTO scores
                   (exam_id, student_id, subject_id, score, is_absent, remark, updated_by)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                score_rows,
            )

            # 建立“学生 → 所在班”的对照，方便后面统计各班缺考人数
            student_class = {
                student["id"]: class_index
                for class_index, students in class_students.items()
                for student in students
            }
            latest_absent = {}
            # 只统计最后一次考试的缺考，用于导入日志
            for exam_id, student_id, sid, score, is_absent, remark, updated_by in score_rows:
                if exam_id == exam_ids[-1] and is_absent:
                    class_index = student_class[student_id]
                    latest_absent[class_index] = latest_absent.get(class_index, 0) + 1

            # 为每个班写一条“导入日志”记录（模拟老师导入了一次成绩表）
            for class_index, students in class_students.items():
                head_username = next(t["username"] for t in TEACHERS if t["head"] == class_index)
                cursor.execute(
                    """INSERT INTO import_logs
                       (teacher_id, exam_id, class_id, subject_id, filename, student_count, absent_count)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (
                        teacher_ids[head_username],
                        exam_ids[-1],
                        class_ids[class_index],
                        None,
                        f"演示数据_{EXAMS[-1]['name']}.xlsx",
                        40,
                        latest_absent.get(class_index, 0),
                    ),
                )

            # ---- 学情标签与奖惩荣誉（基于最近一次考试）----
            latest_exam_id = exam_ids[-1]
            full_total = sum(SUBJECT_FULL.values())    # 七门满分总和
            recent_total = {}                          # 学生最近一次考试总分
            recent_absent = {}                         # 学生最近一次考试缺考门数
            recent_count = {}                          # 学生最近一次考试参加的门数
            for exam_id, student_id, _, score, is_absent, _, _ in score_rows:
                if exam_id != latest_exam_id:
                    continue
                if is_absent:
                    recent_absent[student_id] = recent_absent.get(student_id, 0) + 1
                    continue
                recent_total[student_id] = recent_total.get(student_id, 0.0) + float(score or 0)
                recent_count[student_id] = recent_count.get(student_id, 0) + 1

            # 标签档位：得分率达到某阈值就归为对应标签
            REMARK_TAGS = [
                (0.90, "拔尖", "综合表现优异，稳居前列，可带动同学共同进步。"),
                (0.80, "稳步", "基础扎实，成绩稳步提升，保持当前状态。"),
                (0.65, "中等", "掌握基本内容，部分科目仍需巩固提升。"),
                (0.50, "待提升", "基础不够牢固，建议查漏补缺、加强练习。"),
                (0.00, "预警", "成绩波动较大或偏低，需要重点跟进辅导。"),
            ]
            # 每个标签对应的荣誉/表扬内容
            HONOR_POOL = {
                "拔尖": ("获奖", "学期成绩优秀奖", "综合成绩名列前茅，授予优秀学员表彰。"),
                "稳步": ("表扬", "学习态度积极", "课堂表现认真，作业完成质量较好。"),
                "中等": ("表扬", "学习有进步", "较前次考试有所提升，继续保持。"),
                "待提升": ("警示", "成绩需跟进", "近期成绩下滑，已列入重点辅导名单。"),
                "预警": ("警示", "重点帮扶对象", "基础薄弱，建议家校配合制定提升计划。"),
            }
            # 每个标签获得荣誉的概率
            HONOR_CHANCE = {"拔尖": 1.0, "稳步": 0.5, "中等": 0.25, "待提升": 0.3, "预警": 0.3}

            remark_rows = []
            honor_rows = []
            for student in all_students:
                student_id = student["id"]
                absent = recent_absent.get(student_id, 0)
                # 全部科目都参加且无缺考，才算“完整”，能给标签
                complete = absent == 0 and recent_count.get(student_id, 0) == len(SUBJECT_FULL)
                if not complete:
                    continue
                rate = recent_total[student_id] / full_total     # 总分 ÷ 满分总和 = 总得分率
                tag = next(t for th, t, _ in REMARK_TAGS if rate >= th)
                comment = next(c for th, _, c in REMARK_TAGS if rate >= th)
                class_index = student_class[student_id]
                head_username = next(t["username"] for t in TEACHERS if t["head"] == class_index)
                teacher_id = teacher_ids[head_username]
                remark_rows.append((student_id, latest_exam_id, teacher_id, tag, comment))
                # 按概率决定是否给这个学生写一条荣誉记录
                if random.random() <= HONOR_CHANCE[tag]:
                    category, title, desc = HONOR_POOL[tag]
                    honor_rows.append((student_id, latest_exam_id, teacher_id, category, title, desc))

            # 批量写入学情标签
            cursor.executemany(
                """INSERT INTO student_remarks
                   (student_id, exam_id, teacher_id, tag, comment)
                   VALUES (%s, %s, %s, %s, %s)""",
                remark_rows,
            )
            # 批量写入奖惩荣誉
            cursor.executemany(
                """INSERT INTO honors
                   (student_id, exam_id, teacher_id, category, title, description)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                honor_rows,
            )

        conn.commit()    # 全部成功：一次性提交
    except Exception:
        conn.rollback()  # 出错：撤销全部改动
        raise
    finally:
        conn.close()     # 关闭连接

    # 打印生成结果和演示账号
    print("演示数据写入完成。")
    print(f"  班级：{len(CLASSES)} 个，学生：{len(CLASSES) * 40} 人")
    print(f"  考试：{len(EXAMS)} 次，成绩：{len(CLASSES) * 40 * len(EXAMS) * len(SUBJECTS)} 条")
    print(f"  学情标签：{len(remark_rows)} 条，奖惩荣誉：{len(honor_rows)} 条")
    print("")
    print("演示账号：")
    print("  教务管理员：admin / admin123")
    print("  班主任：    t01 / 123456（2024级计算机应用1班，语文）")
    print("  任课教师：  t04 / 123456（专业课一，三个班）")
    print("  学生：      20240101 / 123456（1 班）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#====================================================================
# 文件 16：services.py
# 位置：学情罗盘-离线注释版\app\services.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“业务查询与统计计算中心”。页面上看到的平均分、及格率、优秀率、
# 名次、分数段分布、历次考试趋势等数字，都由这里算出来。
# 规则：成绩在数据库里是一位小数；缺考的学生不计入平均分、及格率、优秀率。
# 其他文件（页面路由）不自己算，直接调用这里的函数拿结果。
# ============================================================

"""业务查询与统计计算。

所有分数在数据库中为 DECIMAL(5,1)，进入 Python 后统一转 float，
统计时缺考（is_absent=1）不计入平均分、及格率和优秀率。
"""
from collections import OrderedDict       # OrderedDict：保持插入顺序的字典
from datetime import date, datetime      # 日期时间类型

from db import query_all, query_one      # 从 db.py 导入“查全部/查一条”


# --------------------------------------------------------------------------
# 小工具：类型转换与格式化
# --------------------------------------------------------------------------
def to_float(value):
    """把数据库里的小数转成 Python 浮点数；空值原样返回 None。"""
    if value is None:
        return None
    return float(value)


def round1(value):
    """四舍五入保留一位小数（加一个极小值避免浮点误差，如 85.45 不被错误舍入）。"""
    return round(float(value) + 1e-9, 1)


def date_str(value):
    """把日期格式化成“年-月-日”字符串；空值返回空串。"""
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-   %m-%d")
    return str(value)


# --------------------------------------------------------------------------
# 科目 / 考试 / 班级 / 学生 / 老师 的基础查询
# --------------------------------------------------------------------------
def get_subjects():
    """查出全部科目（按显示顺序排列）。"""
    return query_all(
        "SELECT id, code, name, full_score, sort_order FROM subjects ORDER BY sort_order"
    )


def get_subject_map():
    """把科目列表转成“科目编号 → 科目信息”的字典，方便按编号快速查。"""
    return {row["id"]: row for row in get_subjects()}


def get_subject(subject_id):
    """按编号查单个科目。"""
    return query_one(
        "SELECT id, code, name, full_score, sort_order FROM subjects WHERE id = %s",
        (subject_id,),
    )


def total_full_score():
    """所有科目的满分总和（七科满分加起来），保留一位小数。"""
    return round(sum(float(s["full_score"]) for s in get_subjects()), 1)


def list_exams():
    """按考试日期从早到晚列出全部考试（供折线图横轴使用）。"""
    return query_all(
        "SELECT id, name, exam_date, term, remark FROM exams ORDER BY exam_date ASC, id ASC"
    )


def list_exams_desc():
    """考试按日期从晚到早排列（最新的在前）。"""
    return list(reversed(list_exams()))


def get_exam(exam_id):
    """按编号查单次考试信息。"""
    return query_one(
        "SELECT id, name, exam_date, term, remark FROM exams WHERE id = %s", (exam_id,)
    )


def latest_exam():
    """取最近一次考试（日期最新的那一场）。"""
    return query_one(
        "SELECT id, name, exam_date, term, remark FROM exams ORDER BY exam_date DESC, id DESC LIMIT 1"
    )


def get_class(class_id):
    """按编号查班级，并带出班主任姓名。"""
    return query_one(
        """SELECT c.*, u.real_name AS head_name
           FROM classes c LEFT JOIN users u ON u.id = c.head_teacher_id
           WHERE c.id = %s""",
        (class_id,),
    )


def list_classes():
    """列出全部班级，并统计每个班的在册学生人数。"""
    return query_all(
        """SELECT c.*, u.real_name AS head_name,
                  (SELECT COUNT(*) FROM students s WHERE s.class_id = c.id AND s.status = 1) AS student_count
           FROM classes c LEFT JOIN users u ON u.id = c.head_teacher_id
           ORDER BY c.grade, c.name"""
    )


def list_majors():
    """列出所有不同的专业名称（去重）。"""
    return query_all(
        "SELECT DISTINCT major FROM classes WHERE major IS NOT NULL AND major <> '' ORDER BY major"
    )


def get_student(student_id):
    """按学生记录编号查学生，带出班级名、年级、专业。"""
    return query_one(
        """SELECT s.*, u.real_name, u.username, c.name AS class_name, c.grade, c.major
           FROM students s
           JOIN users u ON u.id = s.user_id
           JOIN classes c ON c.id = s.class_id
           WHERE s.id = %s""",
        (student_id,),
    )


def get_student_by_user(user_id):
    """按登录账号编号查对应学生（学生登录后用它找到自己）。"""
    return query_one(
        """SELECT s.*, u.real_name, u.username, c.name AS class_name, c.grade, c.major,
                  c.allow_student_view
           FROM students s
           JOIN users u ON u.id = s.user_id
           JOIN classes c ON c.id = s.class_id
           WHERE s.user_id = %s""",
        (user_id,),
    )


def class_students(class_id):
    """列出某班所有在册学生（学号、性别、姓名），按学号排序。"""
    return query_all(
        """SELECT s.id, s.student_no, s.gender, u.real_name
           FROM students s JOIN users u ON u.id = s.user_id
           WHERE s.class_id = %s AND s.status = 1
           ORDER BY s.student_no""",
        (class_id,),
    )


def list_teachers():
    """列出全部老师，带出是否班主任、任课安排数量。"""
    return query_all(
        """SELECT u.id, u.username, u.real_name, u.is_active,
                  (SELECT c.name FROM classes c WHERE c.head_teacher_id = u.id) AS head_class,
                  (SELECT COUNT(*) FROM teaching_assignments ta WHERE ta.teacher_id = u.id) AS assignment_count
           FROM users u WHERE u.role = 'teacher'
           ORDER BY u.username"""
    )


def get_teacher(teacher_id):
    """按编号查老师。"""
    return query_one(
        "SELECT id, username, real_name, is_active FROM users WHERE id = %s AND role = 'teacher'",
        (teacher_id,),
    )


def get_teacher_assignments(teacher_id):
    """查某位老师的任课安排：教哪个班、哪门课、满分多少。"""
    return query_all(
        """SELECT ta.id, ta.class_id, ta.subject_id,
                  c.name AS class_name, s.name AS subject_name, s.full_score
           FROM teaching_assignments ta
           JOIN classes c ON c.id = ta.class_id
           JOIN subjects s ON s.id = ta.subject_id
           WHERE ta.teacher_id = %s
           ORDER BY c.name, s.sort_order""",
        (teacher_id,),
    )


def teacher_head_classes(teacher_id):
    """查这位老师当班主任的班级。"""
    return query_all(
        "SELECT id, name, grade, major FROM classes WHERE head_teacher_id = %s ORDER BY name",
        (teacher_id,),
    )


def teacher_scopes(teacher_id):
    """返回这位老师能管理的班级范围（权限边界）。

    返回格式：{class_id: {class_id, class_name, is_head, subjects:[...]}}
    班主任对本班全部科目有权；任课教师只对自己教的科目有权。
    """
    scopes = OrderedDict()
    # 先把班主任所带班级登记进来（is_head=True）
    for cls in teacher_head_classes(teacher_id):
        scopes[cls["id"]] = {
            "class_id": cls["id"],
            "class_name": cls["name"],
            "grade": cls["grade"],
            "major": cls["major"],
            "is_head": True,
            "subjects": [],
        }
    # 再读取任课安排，把所教科目挂到对应班级
    rows = query_all(
        """SELECT ta.class_id, c.name AS class_name, c.grade, c.major,
                  ta.subject_id, s.name AS subject_name, s.full_score, s.sort_order
           FROM teaching_assignments ta
           JOIN classes c ON c.id = ta.class_id
           JOIN subjects s ON s.id = ta.subject_id
           WHERE ta.teacher_id = %s
           ORDER BY c.name, s.sort_order""",
        (teacher_id,),
    )
    for row in rows:
        scope = scopes.setdefault(
            row["class_id"],
            {
                "class_id": row["class_id"],
                "class_name": row["class_name"],
                "grade": row["grade"],
                "major": row["major"],
                "is_head": False,
                "subjects": [],
            },
        )
        scope["subjects"].append(
            {
                "id": row["subject_id"],
                "name": row["subject_name"],
                "full_score": float(row["full_score"]),
            }
        )
    return scopes


def teacher_scope(teacher_id, class_id):
    """取这位老师对某个班的权限范围；没有就返回 None。"""
    return teacher_scopes(teacher_id).get(class_id)


def is_head_teacher(teacher_id, class_id):
    """判断这位老师是不是这个班的班主任。"""
    return bool(
        query_one(
            "SELECT 1 AS ok FROM classes WHERE id = %s AND head_teacher_id = %s",
            (class_id, teacher_id),
        )
    )


def can_edit_subject(teacher_id, class_id, subject_id):
    """判断老师能不能改某班某科成绩：班主任放行；任课教师需有该科任教记录。"""
    if is_head_teacher(teacher_id, class_id):
        return True
    return bool(
        query_one(
            """SELECT 1 AS ok FROM teaching_assignments
               WHERE teacher_id = %s AND class_id = %s AND subject_id = %s""",
            (teacher_id, class_id, subject_id),
        )
    )


def teacher_recent_imports(teacher_id, limit=8):
    """查这位老师最近的成绩导入记录（默认最近 8 条），按时间倒序。"""
    return query_all(
        """SELECT il.*, e.name AS exam_name, c.name AS class_name, s.name AS subject_name
           FROM import_logs il
           JOIN exams e ON e.id = il.exam_id
           JOIN classes c ON c.id = il.class_id
           LEFT JOIN subjects s ON s.id = il.subject_id
           WHERE il.teacher_id = %s
           ORDER BY il.created_at DESC, il.id DESC
           LIMIT %s""",
        (teacher_id, limit),
    )


# --------------------------------------------------------------------------
# 成绩矩阵：把某班某次考试的全部学生 × 全部科目读成一张表
# --------------------------------------------------------------------------
def class_matrix(class_id, exam_id):
    """一次取回某班某次考试“全部学生 × 全部科目”的成绩矩阵，并算好总分、名次。"""
    subjects = get_subjects()
    rows = query_all(
        """SELECT st.id AS student_id, st.student_no, u.real_name,
                  sub.id AS subject_id, sc.id AS score_id,
                  sc.score, sc.is_absent, sc.remark
           FROM students st
           JOIN users u ON u.id = st.user_id
           CROSS JOIN subjects sub
           LEFT JOIN scores sc
                  ON sc.student_id = st.id AND sc.subject_id = sub.id AND sc.exam_id = %s
           WHERE st.class_id = %s AND st.status = 1
           ORDER BY st.student_no, sub.sort_order""",
        (exam_id, class_id),
    )
    students = OrderedDict()
    # 把查询结果按学生归组，初步整理每人的各科成绩
    for row in rows:
        student = students.get(row["student_id"])
        if student is None:
            student = {
                "id": row["student_id"],
                "student_no": row["student_no"],
                "name": row["real_name"],
                "scores": {},
                "total": 0.0,
                "absent_count": 0,
                "missing_count": 0,
                "complete": False,
                "rank": None,
            }
            students[row["student_id"]] = student
        recorded = row["score_id"] is not None       # 是否真的有成绩记录
        absent = bool(row["is_absent"]) if recorded else False
        score = to_float(row["score"]) if recorded and not absent else None
        student["scores"][row["subject_id"]] = {
            "score": score,
            "absent": absent,
            "recorded": recorded,
            "remark": row["remark"] or "",
        }

    subject_ids = [s["id"] for s in subjects]
    # 逐人累加总分，统计缺考/未录入门数，并判断是否七科齐全
    for student in students.values():
        total = 0.0
        absent_count = 0
        missing_count = 0
        for subject_id in subject_ids:
            item = student["scores"][subject_id]
            if not item["recorded"]:
                missing_count += 1
            elif item["absent"]:
                absent_count += 1
            else:
                total += item["score"]
        student["total"] = round1(total)
        student["absent_count"] = absent_count
        student["missing_count"] = missing_count
        student["complete"] = absent_count == 0 and missing_count == 0

    # 只有七科齐全（无缺考、无未录入）的学生才参与总分排名；同分并列同名次
    ranked = sorted(
        [s for s in students.values() if s["complete"]],
        key=lambda s: (-s["total"], s["student_no"]),
    )
    previous_total = None
    current_rank = 0
    for index, student in enumerate(ranked, start=1):
        if previous_total is None or student["total"] != previous_total:
            current_rank = index
            previous_total = student["total"]
        student["rank"] = current_rank

    return {
        "class_id": class_id,
        "exam_id": exam_id,
        "subjects": subjects,
        "students": list(students.values()),
    }


def _rerank_students(students):
    """按总分重新计算名次（用于把多个班合并成专业阶段后重排）。"""
    for student in students:
        student["rank"] = None
    ranked = sorted(
        [s for s in students if s["complete"]],
        key=lambda s: (-s["total"], s["student_no"]),
    )
    previous_total = None
    current_rank = 0
    for index, student in enumerate(ranked, start=1):
        if previous_total is None or student["total"] != previous_total:
            current_rank = index
            previous_total = student["total"]
        student["rank"] = current_rank


def classes_by_major(major, grade=None):
    """取同年级、同专业的班级；“未设置”专业不参与专业阶段统计。"""
    if not major or major == "未设置":
        return []
    sql = "SELECT id, name, grade, major FROM classes WHERE major = %s"
    params = [major]
    if grade is not None:
        sql += " AND grade = %s"
        params.append(grade or "")
    sql += " ORDER BY name"
    return query_all(sql, tuple(params))


def major_matrix(major, exam_id, grade=None):
    """把同年级、同专业的所有班级合并到一张表，并按专业阶段重新排名。"""
    classes = classes_by_major(major, grade)
    subjects = get_subjects()
    students = []
    for cls in classes:
        matrix = class_matrix(cls["id"], exam_id)
        for student in matrix["students"]:
            item = dict(student)
            item["class_id"] = cls["id"]
            item["class_name"] = cls["name"]
            students.append(item)
    _rerank_students(students)
    return {
        "class_id": None,
        "exam_id": exam_id,
        "major": major,
        "grade": grade,
        "classes": classes,
        "subjects": subjects,
        "students": students,
    }


def major_summary(major, exam_id, grade=None):
    """专业阶段汇总：班级数、学生数，以及整体统计结果。"""
    matrix = major_matrix(major, exam_id, grade)
    return {
        "major": major,
        "grade": grade,
        "classes": matrix["classes"],
        "class_count": len(matrix["classes"]),
        "student_count": len(matrix["students"]),
        "matrix": matrix,
        "total": total_stats(matrix),
    }


def major_class_ranking(major, exam_id, subject_id=None, grade=None):
    """同专业各班按总分平均分（或指定科目平均分）排名。"""
    rows = []
    for cls in classes_by_major(major, grade):
        matrix = class_matrix(cls["id"], exam_id)
        if subject_id is None:
            stat = total_stats(matrix)
            average = stat["average"]
            count = stat["count"]
        else:
            stat = subject_stats(matrix, subject_id)
            average = stat["average"] if stat else None
            count = stat["count"] if stat else 0
        rows.append(
            {
                "class_id": cls["id"],
                "class_name": cls["name"],
                "average": average,
                "count": count,
                "student_count": len(matrix["students"]),
                "rank": None,
            }
        )
    # 按平均分从高到低排，同分并列同名次
    ranked = [row for row in rows if row["average"] is not None]
    ranked.sort(key=lambda row: (-row["average"], row["class_name"]))
    previous = None
    current = 0
    for index, row in enumerate(ranked, start=1):
        if previous is None or row["average"] != previous:
            current = index
            previous = row["average"]
        row["rank"] = current
    rows.sort(key=lambda row: (row["rank"] is None, row["rank"] or 0, row["class_name"]))
    return {"rows": rows, "subject_id": subject_id, "grade": grade}


def major_trend_data(major, grade=None):
    """同专业各科平均得分率、平均分、总分平均分随每次考试的变化（专业阶段趋势图）。"""
    exams = list_exams()
    subjects = get_subjects()
    result = {
        "major": major,
        "grade": grade,
        "x": [exam["name"] for exam in exams],
        "exam_dates": [date_str(exam["exam_date"]) for exam in exams],
        "subjects": [
            {
                "id": s["id"],
                "name": s["name"],
                "full_score": float(s["full_score"]),
                "rates": [],
                "averages": [],
            }
            for s in subjects
        ],
        "total_average": [],
        "valid_counts": [],
    }
    for exam in exams:
        matrix = major_matrix(major, exam["id"], grade)
        for subject_item in result["subjects"]:
            stat = subject_stats(matrix, subject_item["id"])
            if stat["average"] is None:
                subject_item["rates"].append(None)
                subject_item["averages"].append(None)
            else:
                subject_item["rates"].append(
                    round(stat["average"] / subject_item["full_score"] * 100, 1)
                )
                subject_item["averages"].append(stat["average"])
        total = total_stats(matrix)
        result["total_average"].append(total["average"])
        result["valid_counts"].append(total["count"])
    return result


def student_major_data(student_id, exam_id, major, grade=None):
    """取某学生在专业阶段里的位置：本人成绩、各科统计、整体统计。"""
    matrix = major_matrix(major, exam_id, grade)
    student = next((s for s in matrix["students"] if s["id"] == student_id), None)
    if student is None:
        return None
    stats = {s["id"]: subject_stats(matrix, s["id"]) for s in matrix["subjects"]}
    return {
        "matrix": matrix,
        "student": student,
        "stats": stats,
        "total": total_stats(matrix),
        "class_count": len(matrix["classes"]),
        "student_count": len(matrix["students"]),
        "grade": grade,
    }


def filter_matrix_subjects(matrix, subject_ids):
    """只保留指定科目，用于任课教师只看到自己教的科目（数据隔离）。"""
    allowed = set(subject_ids)
    subjects = [s for s in matrix["subjects"] if s["id"] in allowed]
    students = []
    for student in matrix["students"]:
        row = {
            "id": student["id"],
            "student_no": student["student_no"],
            "name": student["name"],
            "scores": {sid: item for sid, item in student["scores"].items() if sid in allowed},
            "total": 0.0,
            "absent_count": 0,
            "missing_count": 0,
            "complete": False,
            "rank": None,
        }
        total = 0.0
        absent = 0
        missing = 0
        for sid in allowed:
            item = row["scores"].get(sid)
            if item is None or not item["recorded"]:
                missing += 1
            elif item["absent"]:
                absent += 1
            else:
                total += item["score"]
        row["total"] = round1(total)
        row["absent_count"] = absent
        row["missing_count"] = missing
        row["complete"] = absent == 0 and missing == 0 and bool(allowed)
        students.append(row)
    return {
        "class_id": matrix["class_id"],
        "exam_id": matrix["exam_id"],
        "subjects": subjects,
        "students": students,
    }


def band_counts(values, full_score):
    """按得分率把人数分成 4 段：<60%、60~80%、80~90%、≥90%。"""
    bands = [0, 0, 0, 0]
    full = float(full_score) or 1.0
    for value in values:
        rate = float(value) / full
        if rate < 0.60:
            bands[0] += 1
        elif rate < 0.80:
            bands[1] += 1
        elif rate < 0.90:
            bands[2] += 1
        else:
            bands[3] += 1
    return bands


def subject_stats(matrix, subject_id):
    """统计某一科：平均分、最高/最低、及格率、优秀率、分数段人数、缺考/未录入数。"""
    subject = next((s for s in matrix["subjects"] if s["id"] == subject_id), None)
    if subject is None:
        return None
    full = float(subject["full_score"])
    values = []
    absent = 0
    missing = 0
    for student in matrix["students"]:
        item = student["scores"].get(subject_id)
        if item is None or not item["recorded"]:
            missing += 1
        elif item["absent"]:
            absent += 1
        else:
            values.append(float(item["score"]))
    count = len(values)
    average = round1(sum(values) / count) if count else None
    # 及格：得分 ≥ 满分×60%；优秀：≥ 满分×80%
    pass_rate = round(sum(1 for v in values if v >= full * 0.60) / count * 100, 1) if count else 0.0
    excellent_rate = round(sum(1 for v in values if v >= full * 0.80) / count * 100, 1) if count else 0.0
    return {
        "subject": subject,
        "count": count,
        "absent": absent,
        "missing": missing,
        "average": average,
        "max": round1(max(values)) if values else None,
        "min": round1(min(values)) if values else None,
        "pass_rate": pass_rate,
        "excellent_rate": excellent_rate,
        "distribution": {
            "absent": absent,
            "missing": missing,
            "bands": band_counts(values, full),
            "total": count + absent + missing,
        },
    }


def total_stats(matrix):
    """总分统计：只有七科齐全的学生参与总分平均、最高最低、及格率、优秀率。"""
    subjects = matrix["subjects"]
    full = sum(float(s["full_score"]) for s in subjects)
    valid = [s for s in matrix["students"] if s["complete"]]
    values = [s["total"] for s in valid]
    count = len(values)
    absent_students = sum(1 for s in matrix["students"] if s["absent_count"] > 0)
    missing_students = sum(
        1 for s in matrix["students"] if s["missing_count"] > 0 and s["absent_count"] == 0
    )
    pass_rate = round(sum(1 for v in values if v >= full * 0.60) / count * 100, 1) if count else 0.0
    excellent_rate = round(sum(1 for v in values if v >= full * 0.80) / count * 100, 1) if count else 0.0
    return {
        "full_score": round1(full),
        "class_size": len(matrix["students"]),
        "count": count,
        "absent_students": absent_students,
        "missing_students": missing_students,
        "average": round1(sum(values) / count) if count else None,
        "max": round1(max(values)) if values else None,
        "min": round1(min(values)) if values else None,
        "pass_rate": pass_rate,
        "excellent_rate": excellent_rate,
        "distribution": {
            "absent": absent_students,
            "missing": missing_students,
            "bands": band_counts(values, full),
            "total": len(matrix["students"]),
        },
    }


def class_average_rates(matrix):
    """各科平均分与平均得分率（供班级各科对比图）。"""
    rates = []
    averages = []
    for subject in matrix["subjects"]:
        stat = subject_stats(matrix, subject["id"])
        rates.append(stat["average"] and round(stat["average"] / float(subject["full_score"]) * 100, 1) or 0)
        averages.append(stat["average"] or 0)
    return {"rates": rates, "averages": averages}


def subject_rank(matrix, subject_id):
    """某一科的班内名次：按分数从高到低排，同分并列，返回“学生编号→名次”。"""
    rows = []
    for student in matrix["students"]:
        item = student["scores"].get(subject_id)
        if item and item["recorded"] and not item["absent"]:
            rows.append((student["id"], float(item["score"]), student["student_no"]))
    rows.sort(key=lambda item: (-item[1], item[2]))
    ranks = {}
    previous = None
    current = 0
    for index, (student_id, score, _) in enumerate(rows, start=1):
        if previous is None or score != previous:
            current = index
            previous = score
        ranks[student_id] = current
    return ranks


# --------------------------------------------------------------------------
# 趋势与个人数据
# --------------------------------------------------------------------------
def class_trend_data(class_id):
    """某班历次考试：各科平均得分率、平均分、总分平均分的变化（班级趋势图）。"""
    exams = list_exams()
    subjects = get_subjects()
    result = {
        "x": [exam["name"] for exam in exams],
        "exam_dates": [date_str(exam["exam_date"]) for exam in exams],
        "subjects": [
            {"id": s["id"], "name": s["name"], "full_score": float(s["full_score"]), "rates": [], "averages": []}
            for s in subjects
        ],
        "total_average": [],
        "valid_counts": [],
    }
    for exam in exams:
        matrix = class_matrix(class_id, exam["id"])
        for subject_item in result["subjects"]:
            stat = subject_stats(matrix, subject_item["id"])
            if stat["average"] is None:
                subject_item["rates"].append(None)
                subject_item["averages"].append(None)
            else:
                subject_item["rates"].append(
                    round(stat["average"] / subject_item["full_score"] * 100, 1)
                )
                subject_item["averages"].append(stat["average"])
        total = total_stats(matrix)
        result["total_average"].append(total["average"])
        result["valid_counts"].append(total["count"])
    return result


def student_history(student_id, class_id, major=None, grade=None):
    """某学生历次考试记录：本人成绩、班级平均分，以及专业阶段名次（若有）。"""
    history = []
    for exam in list_exams():
        matrix = class_matrix(class_id, exam["id"])
        student = next((s for s in matrix["students"] if s["id"] == student_id), None)
        if student is None:
            continue
        total = total_stats(matrix)
        major_rank = None
        major_average = None
        major_size = None
        if major:
            major_data = major_matrix(major, exam["id"], grade)
            major_student = next(
                (s for s in major_data["students"] if s["id"] == student_id), None
            )
            if major_student is not None:
                major_rank = major_student["rank"]
                major_total = total_stats(major_data)
                major_average = major_total["average"]
                major_size = len(major_data["students"])
        history.append(
            {
                "exam": exam,
                "student": student,
                "class_average": total["average"],
                "valid_count": total["count"],
                "class_size": total["class_size"],
                "major_rank": major_rank,
                "major_average": major_average,
                "major_size": major_size,
            }
        )
    return history


def student_exam_data(student_id, exam_id, class_id):
    """某学生单次考试详情：本人各科成绩、各科统计、班级平均。"""
    matrix = class_matrix(class_id, exam_id)
    student = next((s for s in matrix["students"] if s["id"] == student_id), None)
    if student is None:
        return None
    stats = {s["id"]: subject_stats(matrix, s["id"]) for s in matrix["subjects"]}
    return {
        "matrix": matrix,
        "student": student,
        "stats": stats,
        "total": total_stats(matrix),
        "class_rates": class_average_rates(matrix),
    }


def student_trend_data(student_id, class_id, major=None, grade=None):
    """某学生历次考试趋势：本人成绩、班级平均分、专业平均分（个人趋势图）。"""
    exams = list_exams()
    subjects = get_subjects()
    data = {
        "x": [exam["name"] for exam in exams],
        "exam_dates": [date_str(exam["exam_date"]) for exam in exams],
        "subjects": [
            {
                "id": s["id"],
                "name": s["name"],
                "full_score": float(s["full_score"]),
                "own": [],
                "average": [],
                "major_average": [],
                "absent": [],
            }
            for s in subjects
        ],
        "total": {
            "own": [],
            "average": [],
            "major_average": [],
            "absent": [],
            "full_score": total_full_score(),
        },
    }
    for exam in exams:
        matrix = class_matrix(class_id, exam["id"])
        student = next((s for s in matrix["students"] if s["id"] == student_id), None)
        if student is None:
            continue
        major_data = major_matrix(major, exam["id"], grade) if major else None
        for subject_item in data["subjects"]:
            sid = subject_item["id"]
            item = student["scores"][sid]
            if item["recorded"] and item["absent"]:
                subject_item["own"].append(0)
                subject_item["absent"].append(len(subject_item["own"]) - 1)
            elif item["recorded"]:
                subject_item["own"].append(float(item["score"]))
            else:
                subject_item["own"].append(None)
            stat = subject_stats(matrix, sid)
            subject_item["average"].append(stat["average"])
            major_stat = subject_stats(major_data, sid) if major_data else None
            subject_item["major_average"].append(major_stat["average"] if major_stat else None)
        total = total_stats(matrix)
        if student["absent_count"] > 0:
            data["total"]["own"].append(0)
            data["total"]["absent"].append(len(data["total"]["own"]) - 1)
        elif student["complete"]:
            data["total"]["own"].append(student["total"])
        else:
            data["total"]["own"].append(None)
        data["total"]["average"].append(total["average"])
        major_total = total_stats(major_data) if major_data else None
        data["total"]["major_average"].append(major_total["average"] if major_total else None)
    return data


# --------------------------------------------------------------------------
# 管理端统计
# --------------------------------------------------------------------------
def admin_counts():
    """首页统计卡片：老师数、学生数、班级数、考试数、成绩条数。"""
    return {
        "teachers": query_one("SELECT COUNT(*) AS n FROM users WHERE role = 'teacher'")["n"],
        "students": query_one("SELECT COUNT(*) AS n FROM students WHERE status = 1")["n"],
        "classes": query_one("SELECT COUNT(*) AS n FROM classes")["n"],
        "exams": query_one("SELECT COUNT(*) AS n FROM exams")["n"],
        "scores": query_one("SELECT COUNT(*) AS n FROM scores")["n"],
    }


def list_exams_with_counts():
    """列出全部考试，并带出每场的成绩条数和参加人数。"""
    return query_all(
        """SELECT e.*,
                  COUNT(sc.id) AS score_count,
                  COUNT(DISTINCT sc.student_id) AS student_count
           FROM exams e LEFT JOIN scores sc ON sc.exam_id = e.id
           GROUP BY e.id
           ORDER BY e.exam_date DESC, e.id DESC"""
    )


def list_students(class_id=None, keyword=None):
    """按班级、关键词（学号或姓名）筛选学生列表。"""
    sql = """SELECT s.id, s.student_no, s.gender, s.status, s.class_id,
                    u.real_name, u.username, c.name AS class_name
             FROM students s
             JOIN users u ON u.id = s.user_id
             JOIN classes c ON c.id = s.class_id
             WHERE 1 = 1"""
    params = []
    if class_id:
        sql += " AND s.class_id = %s"
        params.append(class_id)
    if keyword:
        sql += " AND (s.student_no LIKE %s OR u.real_name LIKE %s)"
        like = f"%{keyword}%"
        params.extend([like, like])
    sql += " ORDER BY c.name, s.student_no"
    return query_all(sql, tuple(params))


def exam_score_count(exam_id):
    """某场考试已录入的成绩条数。"""
    row = query_one("SELECT COUNT(*) AS n FROM scores WHERE exam_id = %s", (exam_id,))
    return row["n"] if row else 0


# --------------------------------------------------------------------------
# 学情标签与荣誉记录
# --------------------------------------------------------------------------
REMARK_TAGS = ["拔尖", "稳步", "中等", "待提升", "预警"]   # 五档标签固定顺序


def class_remark_distribution(class_id, exam_id):
    """本班本次考试各学情标签的人数，按固定五档顺序返回（供环形图）。

    只统计“已通过审批”的评语：AI 生成的草稿在班主任审批前不进环形图。
    """
    rows = query_all(
        """SELECT r.tag AS tag, COUNT(*) AS n
           FROM student_remarks r
           JOIN students s ON s.id = r.student_id
           WHERE s.class_id = %s AND r.exam_id = %s AND r.review_status = '已通过'
           GROUP BY r.tag""",
        (class_id, exam_id),
    )
    count_by_tag = {row["tag"]: int(row["n"]) for row in rows}
    return [{"name": tag, "value": count_by_tag.get(tag, 0)} for tag in REMARK_TAGS]


def class_honors(class_id, exam_id, limit=30):
    """本班本次考试的奖惩荣誉记录，按记录倒序取最近若干条。"""
    return query_all(
        """SELECT h.id, h.category, h.title, h.description, h.created_at,
                  u.real_name AS student_name, s.student_no
           FROM honors h
           JOIN students s ON s.id = h.student_id
           JOIN users u ON u.id = s.user_id
           WHERE s.class_id = %s AND h.exam_id = %s
           ORDER BY h.id DESC
           LIMIT %s""",
        (class_id, exam_id, limit),
    )


def subject_rate_compare(matrix):
    """各科平均得分率对比：返回科目名和得分率(%)，按得分率从高到低排。"""
    items = []
    for subject in matrix["subjects"]:
        stat = subject_stats(matrix, subject["id"])
        if stat["average"] is not None:
            rate = stat["average"] / float(subject["full_score"]) * 100
        else:
            rate = 0
        items.append({"name": subject["name"], "rate": round(rate, 1)})
    items.sort(key=lambda item: item["rate"], reverse=True)
    return items

#====================================================================
# 文件 17：sync_merge.py
# 位置：学情罗盘-离线注释版\app\sync_merge.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 手机版和电脑版各有一份数据库，这个文件负责两件事：
#   1) build_package()：把本机数据打包成一个字典（导出成 json、局域网同步都用它）；
#   2) merge_package()：把另一端送来的包合并进本机数据库。
#
# 【合并规则：改得更多的一方说了算（version 版本号）】
#   每条成绩/评语都带一个 version（这条记录被改过多少次，每次改动 +1）：
#     对方版本 > 本机版本  -> 用对方的覆盖
#     对方版本 < 本机版本  -> 本机更新，跳过
#     版本相同且内容相同   -> 跳过（顺便把版本号对齐，避免两边计数越差越远）
#     版本相同但内容不同   -> 分叉冲突，不覆盖，列出来交人工裁决
#
# 为什么不用 updated_at（修改时间）比大小：手机 SQLite 的时间是 UTC、
# 电脑 MySQL 是本地时间，两者差 8 小时，直接比会判错。版本号跟时区无关，更稳。
# updated_at 仍然放进包里，只用于页面上显示“这条是什么时候改的”。
# 手机端和电脑端都用这一份代码，所以两边规则完全一致。
# ============================================================

from datetime import datetime, timedelta

SYNC_FORMAT = "luopan-sync-v1"   # 数据包格式标记，防止拿错文件
_TIME_FMT = "%Y-%m-%d %H:%M:%S"


def _is_mobile():
    """判断当前跑的是不是手机端（手机端数据库时间存的是 UTC，显示前要 +8）。"""
    try:
        from flask import current_app
        return bool(current_app.config.get("LUOPAN_MOBILE"))
    except Exception:                  # noqa: BLE001
        import os
        return bool(os.getenv("LUOPAN_MOBILE"))


def _to_local(stamp):
    """把数据库里的时间串换算成本地时间（手机端 +8 小时），仅用于显示。"""
    if not stamp:
        return None
    text = str(stamp)[:19]
    try:
        dt = datetime.strptime(text, _TIME_FMT)
    except ValueError:
        return None
    if _is_mobile():
        dt += timedelta(hours=8)
    return dt


def _fmt_score(score, is_absent):
    """把一条成绩显示成人能看的样子：缺考 / 未录 / 88.5 分。"""
    if is_absent:
        return "缺考"
    if score is None:
        return "未录"
    return f"{float(score):.1f} 分"


def name_maps(query_all):
    """批量把 id 翻成名字，避免报告里全是数字。"""
    return {
        "students": {r["id"]: r["real_name"] for r in query_all(
            "SELECT s.id, u.real_name FROM students s JOIN users u ON u.id = s.user_id"
        )},
        "subjects": {r["id"]: r["name"] for r in query_all("SELECT id, name FROM subjects")},
        "exams": {r["id"]: r["name"] for r in query_all("SELECT id, name FROM exams")},
    }


def label_of(maps, exam_id, student_id, subject_id=None):
    """拼出“第二次月考 · 章慧敏 · 数学”这样的可读标签。"""
    parts = []
    if subject_id is not None:
        parts.append(maps["subjects"].get(subject_id, f"科目{subject_id}"))
    parts.append(maps["students"].get(student_id, f"学生{student_id}"))
    parts.append(maps["exams"].get(exam_id, f"考试{exam_id}"))
    return " · ".join(parts)


def build_package(query_all, source="desktop"):
    """把本机的成绩和评语打包成字典（只含成绩与评语，不含账号密码）。"""
    def local_text(stamp):
        dt = _to_local(stamp)
        return dt.strftime(_TIME_FMT) if dt else None

    return {
        "format": SYNC_FORMAT,
        "exported_at": datetime.now().strftime(_TIME_FMT),
        "source": source,
        "scores": [
            {
                "exam_id": r["exam_id"],
                "student_id": r["student_id"],
                "subject_id": r["subject_id"],
                "score": None if r["score"] is None else float(r["score"]),
                "is_absent": int(r["is_absent"]),
                "remark": r["remark"],
                "version": int(r["version"] or 0),
                "updated_at": local_text(r["updated_at"]),   # 只用于显示
            }
            for r in query_all(
                "SELECT exam_id, student_id, subject_id, score, is_absent, remark,"
                " version, updated_at FROM scores"
            )
        ],
        "remarks": [
            {
                "student_id": r["student_id"],
                "exam_id": r["exam_id"],
                "tag": r["tag"],
                "comment": r["comment"],
                "review_status": r["review_status"],
                "version": int(r["version"] or 0),
                # 评语表没有 updated_at，用“创建时间/审批时间”里更晚的那个当作最后修改时间
                "updated_at": local_text(max(filter(None, [r["created_at"], r["reviewed_at"]]),
                                            default=None)),
            }
            for r in query_all(
                "SELECT student_id, exam_id, tag, comment, review_status,"
                " version, created_at, reviewed_at FROM student_remarks"
            )
        ],
    }


def merge_package(payload, operator_id, query_all, transaction):
    """把别人的数据包合并进本机。返回统计信息（不做页面渲染，手机/电脑都能用）。

    参数 operator_id：执行合并的账号 id，写进 updated_by / teacher_id。
    """
    if payload.get("format") != SYNC_FORMAT:
        raise ValueError("数据包格式不对，请用「导出数据包」生成的文件")

    scores = payload.get("scores") or []
    remarks = payload.get("remarks") or []
    maps = name_maps(query_all)
    stats = {
        "scores_new": 0, "scores_updated": 0, "scores_skip": 0, "scores_conflict": 0,
        "remarks_new": 0, "remarks_updated": 0, "remarks_skip": 0, "remarks_conflict": 0,
    }
    changes = []
    conflicts = []

    with transaction() as cursor:
        # ---------------- 成绩 ----------------
        for row in scores:
            exam_id = int(row["exam_id"])
            student_id = int(row["student_id"])
            subject_id = int(row["subject_id"])
            their_version = int(row.get("version") or 0)
            their_score = row.get("score")
            their_absent = 1 if row.get("is_absent") else 0
            their_remark = row.get("remark")
            label = label_of(maps, exam_id, student_id, subject_id)

            cursor.execute(
                "SELECT score, is_absent, remark, version FROM scores"
                " WHERE exam_id = %s AND student_id = %s AND subject_id = %s",
                (exam_id, student_id, subject_id),
            )
            current = cursor.fetchone()
            if current is None:
                cursor.execute(
                    "INSERT INTO scores (exam_id, student_id, subject_id, score, is_absent,"
                    " remark, updated_by, version) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                    (exam_id, student_id, subject_id, their_score, their_absent, their_remark,
                     operator_id, max(their_version, 1)),
                )
                stats["scores_new"] += 1
                changes.append(("新增", label, "（无）", _fmt_score(their_score, their_absent)))
                continue

            my_version = int(current["version"] or 0)
            same = (
                (current["score"] is None and their_score is None)
                or (current["score"] is not None and their_score is not None
                    and abs(float(current["score"]) - float(their_score)) < 1e-9)
            ) and int(current["is_absent"]) == their_absent

            if same:
                stats["scores_skip"] += 1
                # 内容一样但对方计数更大：把版本号追平，避免两边计数越差越远
                if their_version > my_version:
                    cursor.execute(
                        "UPDATE scores SET version = %s WHERE exam_id = %s AND student_id = %s"
                        " AND subject_id = %s",
                        (their_version, exam_id, student_id, subject_id),
                    )
            elif their_version > my_version:
                cursor.execute(
                    "UPDATE scores SET score = %s, is_absent = %s, remark = %s,"
                    " updated_by = %s, version = %s"
                    " WHERE exam_id = %s AND student_id = %s AND subject_id = %s",
                    (their_score, their_absent, their_remark, operator_id,
                     my_version + 1, exam_id, student_id, subject_id),
                )
                stats["scores_updated"] += 1
                changes.append(("覆盖", label,
                                _fmt_score(current["score"], current["is_absent"]),
                                _fmt_score(their_score, their_absent)))
            elif their_version < my_version:
                stats["scores_skip"] += 1
            else:
                stats["scores_conflict"] += 1
                conflicts.append(
                    f"{label}：对面 {_fmt_score(their_score, their_absent)}，"
                    f"本机 {_fmt_score(current['score'], current['is_absent'])}"
                    f"（两边改动次数相同但内容不一样，需要人工确认以哪边为准）"
                )

        # ---------------- 学情评语 ----------------
        for row in remarks:
            student_id = int(row["student_id"])
            exam_id = int(row["exam_id"])
            their_version = int(row.get("version") or 0)
            their_tag = row.get("tag")
            their_comment = row.get("comment")
            their_status = row.get("review_status") or "待审批"
            label = label_of(maps, exam_id, student_id)

            cursor.execute(
                "SELECT tag, comment, review_status, version FROM student_remarks"
                " WHERE student_id = %s AND exam_id = %s",
                (student_id, exam_id),
            )
            current = cursor.fetchone()
            if current is None:
                cursor.execute(
                    "INSERT INTO student_remarks (student_id, exam_id, teacher_id, tag,"
                    " comment, review_status, version) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (student_id, exam_id, operator_id, their_tag, their_comment,
                     their_status, max(their_version, 1)),
                )
                stats["remarks_new"] += 1
                changes.append(("新增", label + " · 评语", "（无）", their_tag or ""))
                continue

            my_version = int(current["version"] or 0)
            same = (current["tag"] == their_tag
                    and (current["comment"] or "") == (their_comment or "")
                    and current["review_status"] == their_status)
            if same:
                stats["remarks_skip"] += 1
                if their_version > my_version:
                    cursor.execute(
                        "UPDATE student_remarks SET version = %s WHERE student_id = %s AND exam_id = %s",
                        (their_version, student_id, exam_id),
                    )
            elif their_version > my_version:
                cursor.execute(
                    "UPDATE student_remarks SET tag = %s, comment = %s, review_status = %s,"
                    " teacher_id = %s, version = %s WHERE student_id = %s AND exam_id = %s",
                    (their_tag, their_comment, their_status, operator_id,
                     my_version + 1, student_id, exam_id),
                )
                stats["remarks_updated"] += 1
                changes.append(("覆盖", label + " · 评语", current["tag"] or "", their_tag or ""))
            elif their_version < my_version:
                stats["remarks_skip"] += 1
            else:
                stats["remarks_conflict"] += 1
                conflicts.append(f"{label} · 评语：两边修改次数相同但内容不同，需要人工确认")

    total_new = stats["scores_new"] + stats["remarks_new"]
    total_updated = stats["scores_updated"] + stats["remarks_updated"]
    total_skip = stats["scores_skip"] + stats["remarks_skip"]
    total_conflict = stats["scores_conflict"] + stats["remarks_conflict"]
    return {
        "exported_at": payload.get("exported_at"),
        "source": payload.get("source"),
        "stats": stats,
        "total_new": total_new,
        "total_updated": total_updated,
        "total_skip": total_skip,
        "total_conflict": total_conflict,
        "changes": changes,
        "conflicts": conflicts,
    }

#====================================================================
# 文件 18：tools\ensure_db.py
# 位置：学情罗盘-离线注释版\app\tools\ensure_db.py
#====================================================================

# -*- coding: utf-8 -*-
# ============================================================
# 【本文件是干什么的】
# 这是“首次启动自检脚本”。网站启动前先运行它：
# - 如果数据库已经建好（成绩表存在），就什么都不做，直接放行；
# - 如果是第一次运行（还没建表），就自动建表并写入演示数据。
# 由一键启动 bat 调用，也可单独运行。
# ============================================================

import subprocess                      # subprocess：用来调用别的程序（这里调用建库脚本）
import sys                             # sys：拿到当前解释器路径、退出程序
from pathlib import Path               # Path：拼路径

import pymysql                         # pymysql：连接 MySQL

# 本脚本在 <包根>\app\tools\，上溯两级到 app 目录（程序根）
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))          # 把程序根加进搜索路径，才能 import config

from config import Config  # noqa: E402   # 导入数据库连接配置（忽略导入位置的样式提示）


def _table_exists(conn, table: str) -> bool:
    """检查指定表在数据库里是否已经存在（通过查询系统表 information_schema 判断）。"""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema = %s AND table_name = %s",
            (Config.DB_NAME, table),
        )
        return cur.fetchone()[0] > 0   # 查到至少一行，说明表已存在


def main() -> int:
    # 先连上数据库（只连库，不指定具体库名）
    try:
        conn = pymysql.connect(
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            charset="utf8mb4",
            autocommit=True,
        )
    except pymysql.err.OperationalError as exc:
        print(f"[数据库] 连接失败：{exc}")
        print("请确认 MySQL 已启动，且 .env 中的 DB_USER / DB_PASSWORD 正确。")
        return 1

    with conn:
        # 成绩表 scores 已存在 → 说明数据库初始化过，跳过造数
        if _table_exists(conn, "scores"):
            print("[数据库] 已初始化，跳过建表与造数。")
            return 0
        print("[数据库] 首次运行，开始建表并写入演示数据 ...")

    # 首次运行：调用 init_db.py --demo 完成建表和演示数据写入
    result = subprocess.run(
        [sys.executable, str(ROOT / "init_db.py"), "--demo"],
        cwd=ROOT,
    )
    return result.returncode   # 把建库脚本的退出码原样返回


if __name__ == "__main__":
    sys.exit(main())

#====================================================================
# 文件 19：tools\mock_llm_server.py
# 位置：学情罗盘-离线注释版\app\tools\mock_llm_server.py
#====================================================================

# -*- coding: utf-8 -*-
"""极简模拟『OpenAI 兼容』服务：答辩演示用，真实走 HTTP，不是打桩。

启动：双击根目录「启动-模拟AI.bat」，或  python app\tools\mock_llm_server.py 8099
日志：脚本同目录下的 mock_llm_log.jsonl，记录每次请求的鉴权头、模型、温度、消息内容
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8099
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mock_llm_log.jsonl")

COMMENT = "本次语文表现较好，高于班级平均；数学与专业课二低于班均较多，建议每天固定 20 分钟做基础题专项训练。"


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8")
        try:
            body = json.loads(raw)
        except ValueError:
            self.send_response(400)
            self.end_headers()
            return

        auth = self.headers.get("Authorization", "")
        with open(LOG, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({
                "path": self.path,
                "auth": auth,
                "model": body.get("model"),
                "temperature": body.get("temperature"),
                "max_tokens": body.get("max_tokens"),
                "messages": body.get("messages"),
            }, ensure_ascii=False) + "\n")

        payload = {
            "id": "chatcmpl-mock",
            "object": "chat.completion",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": COMMENT},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 40, "total_tokens": 160},
        }
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        return


if __name__ == "__main__":
    print("mock llm listening on %d" % PORT, flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()

#====================================================================
# 文件 20：tools\start_mysql.py
# 位置：学情罗盘-离线注释版\app\tools\start_mysql.py
#====================================================================

# -*- coding: utf-8 -*-
# ============================================================
# 【本文件是干什么的】
# 这是“数据库启动脚本”。离线包里自带了一个绿色版 MySQL，不用在电脑上安装。
# 本脚本负责把 mysqld（数据库服务）拉起来，并一直等到它能正常连接。
#
# 一个特别处理：Windows 版 MySQL 不支持把程序/数据放在含中文的路径下，
# 遇到中文路径会直接崩溃。所以本脚本分两种情况：
# - 文件夹路径是纯英文：直接用包内的 mysql/server、mysql/data；
# - 文件夹路径含中文：在系统的英文临时目录里建两个“目录联接（junction）”，
#   把 server、data 指过去，用英文路径启动（联接只是“快捷方式”，
#   不复制文件，数据仍然写回原文件夹/U盘）。
#
# 由「启动-学情罗盘.bat」调用，也可单独运行：
#     runtime\python\python.exe app\tools\start_mysql.py
# ============================================================

import os                                  # os：读环境变量、判断路径
import subprocess                          # subprocess：调用系统命令（mklink、mysqld、mysqladmin）
import sys                                 # sys：退出程序
import time                                # time：等待重试用的 sleep
from pathlib import Path                   # Path：拼路径

# 脚本位于 <包根>\app\tools\，上溯三级（tools→app→包根）找到包根目录
ROOT = Path(__file__).resolve().parent.parent.parent
MYSQL_DIR = ROOT / "mysql"                 # 包内 mysql 文件夹
SERVER_DIR = MYSQL_DIR / "server"         # 数据库程序目录
DATA_DIR = MYSQL_DIR / "data"             # 数据库数据目录

HOST = "127.0.0.1"                         # 只监听本机
PORT = 3306                                # MySQL 默认端口
ROOT_PASSWORD = "Luopan2024"               # 数据库 root 密码
READY_RETRIES = 30                         # 最多连续探测 30 秒，等数据库就绪


def _is_ascii(text: str) -> bool:
    """判断一段文字是不是纯英文（不含中文等非 ASCII 字符）。能编码成 ASCII 就是纯英文。"""
    try:
        text.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def _candidate_run_dirs():
    """给出两个候选的英文临时目录：优先用户目录下的 LuopanRun，其次 Windows\\Temp。"""
    dirs = []
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        dirs.append(Path(local_app) / "LuopanRun")
    dirs.append(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Temp" / "LuopanRun")
    return dirs


def _remove_junction(link: Path) -> None:
    """删除目录联接本身。注意：只删“快捷方式”，绝不递归删除它指向的真实文件夹。"""
    if not link.exists() and not link.is_symlink():
        return
    subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True, check=False)


def _prepare_junction() -> Path:
    """在英文临时目录里准备 server / data 两个联接，返回这个临时运行目录。"""
    last_error = None
    for run_dir in _candidate_run_dirs():
        if not _is_ascii(str(run_dir)):       # 候选目录本身含中文就跳过
            continue
        try:
            run_dir.mkdir(parents=True, exist_ok=True)   # 确保目录存在
            probe = run_dir / ".write_probe"             # 写一个小文件测试是否可写
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
        except OSError as exc:
            last_error = exc                         # 不可写就试下一个候选
            continue

        # 先清掉上次残留的同名联接
        for name in ("server", "data"):
            _remove_junction(run_dir / name)

        # 建立联接：server → 包内程序目录，data → 包内数据目录
        for name, target in (("server", SERVER_DIR), ("data", DATA_DIR)):
            link = run_dir / name
            result = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                capture_output=True, text=True, errors="replace",
            )
            if not link.exists():
                last_error = RuntimeError((result.stdout + result.stderr).strip())
                raise last_error
        return run_dir

    raise RuntimeError(f"无法在可写的英文临时目录创建联接：{last_error}")


def _mysqladmin_exe(basedir: Path) -> Path:
    """拼出 mysqladmin.exe（数据库管理小工具，用来 ping 检测是否就绪）的路径。"""
    return basedir / "bin" / "mysqladmin.exe"


def _ping(basedir: Path) -> bool:
    """用 mysqladmin ping 探测数据库是否已经能响应：返回 True 表示在线。"""
    admin = _mysqladmin_exe(basedir)
    if not admin.exists():
        return False
    result = subprocess.run(
        [str(admin), "-h", HOST, "-P", str(PORT), "-u", "root",
         f"-p{ROOT_PASSWORD}", "ping"],
        capture_output=True, text=True, errors="replace",
    )
    return result.returncode == 0


def _already_running() -> bool:
    """检查数据库是不是已经在跑了（避免重复启动）。"""
    return _ping(SERVER_DIR) or _ping(SERVER_DIR.parent / "server")


def main() -> int:
    # 已经在运行就直接跳过
    if _already_running():
        print("[数据库] 检测到数据库已在运行，跳过启动。")
        return 0

    # 判断包根路径是否含中文：含中文才需要建英文联接
    use_junction = not _is_ascii(str(ROOT))
    if use_junction:
        try:
            run_dir = _prepare_junction()
        except Exception as exc:  # noqa: BLE001 - 需把原因透出给现场操作者
            print(f"[数据库] 中文路径自动映射失败：{exc}")
            print("请把整个离线文件夹改放到纯英文路径（例如 D:\\luopan 或 U 盘根目录）后重试。")
            return 1
        basedir = run_dir / "server"     # 用英文联接路径作为程序目录
        datadir = run_dir / "data"        # 用英文联接路径作为数据目录
        logerr = run_dir / "error.log"    # 错误日志写在临时目录
        print(f"[数据库] 检测到文件夹路径含中文，已映射到英文目录：{run_dir}")
    else:
        # 纯英文路径：直接用包内目录
        basedir = SERVER_DIR
        datadir = DATA_DIR
        logerr = MYSQL_DIR / "error.log"

    # 确认 mysqld 程序存在
    mysqld = basedir / "bin" / "mysqld.exe"
    if not mysqld.exists():
        print(f"[数据库] 未找到数据库程序：{mysqld}")
        return 1

    # 组装启动参数：程序目录、数据目录、日志、端口、监听地址、字符集、最大连接数
    args = [
        str(mysqld),
        f"--basedir={basedir}",
        f"--datadir={datadir}",
        f"--log-error={logerr}",
        f"--port={PORT}",
        f"--bind-address={HOST}",
        "--character-set-server=utf8mb4",
        "--collation-server=utf8mb4_0900_ai_ci",
        "--max-connections=100",
    ]
    # 后台拉起 mysqld，且不弹黑色窗口（CREATE_NO_WINDOW）
    subprocess.Popen(args, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    # 每秒探测一次，最多 30 秒，直到数据库能响应
    for _ in range(READY_RETRIES):
        time.sleep(1)
        if _ping(basedir):
            print("[数据库] 启动成功。")
            return 0

    # 超时仍没起来：提示看日志
    print("[数据库] 30 秒内未启动成功，请查看日志文件最后几行：")
    print("        ", logerr)
    return 1


if __name__ == "__main__":
    sys.exit(main())

#====================================================================
# 文件 21：tools\stop_mysql.py
# 位置：学情罗盘-离线注释版\app\tools\stop_mysql.py
#====================================================================

# -*- coding: utf-8 -*-
# ============================================================
# 【本文件是干什么的】
# 这是“数据库关闭脚本”。先让 MySQL 优雅地关机，再兜底结束残留进程，
# 最后清理启动时在临时目录建的联接（只删联接，不删包内数据）。
# 由「关闭-数据库.bat」调用，也可单独运行。
# ============================================================

import os                                  # os：读环境变量
import subprocess                          # subprocess：调用 mysqladmin、taskkill、rmdir
import sys                                 # sys：退出程序
import time                                # time：关闭后等待
from pathlib import Path                   # Path：拼路径

# 脚本位于 <包根>\app\tools\，上溯三级到包根
ROOT = Path(__file__).resolve().parent.parent.parent


def _candidate_run_dirs():
    """和启动脚本一致，给出两个候选英文临时目录。"""
    dirs = []
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        dirs.append(Path(local_app) / "LuopanRun")
    dirs.append(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Temp" / "LuopanRun")
    return dirs


def _admin_candidates():
    """按“英文临时目录 → 包内目录”的顺序找 mysqladmin.exe。"""
    for run_dir in _candidate_run_dirs():
        yield run_dir / "server" / "bin" / "mysqladmin.exe"
    yield ROOT / "mysql" / "server" / "bin" / "mysqladmin.exe"


def _remove_junction(link: Path) -> None:
    """删除联接本身，不碰它指向的真实文件夹。"""
    if not link.exists() and not link.is_symlink():
        return
    subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True, check=False)


def main() -> int:
    # 找到第一个存在的 mysqladmin.exe
    admin = next((exe for exe in _admin_candidates() if exe.exists()), None)

    if admin is not None:
        # 用 mysqladmin shutdown 让数据库优雅关闭（正常保存数据后退出）
        subprocess.run(
            [str(admin), "-h", "127.0.0.1", "-u", "root",
             "-pLuopan2024", "shutdown"],
            capture_output=True, text=True, errors="replace",
        )

    time.sleep(2)
    # 兜底：万一还有没退干净的 mysqld 进程，按映像名强制结束
    subprocess.run(["taskkill", "/IM", "mysqld.exe", "/F"],
                   capture_output=True, text=True, errors="replace")

    # 清理临时目录里的 server / data 联接（只删联接，不删包内数据）
    for run_dir in _candidate_run_dirs():
        for name in ("server", "data"):
            _remove_junction(run_dir / name)

    print("[数据库] 已关闭。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#====================================================================
# 文件 22：luopan\app.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\app.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是网站的“总装车间”。它创建网站对象、加载配置、连接数据库、
# 把四个分区（登录/管理员/老师/学生）挂上去、定义首页跳转、
# 定义页面上数字的显示格式、以及各种出错页面。
# 别的文件导入本文件时，就会得到一个已经装好的网站 app。
# ============================================================

import secrets                          # secrets：生成随机密钥
from datetime import date, datetime     # date/datetime：处理日期时间
from pathlib import Path                # Path：方便地拼出文件路径

from flask import Flask, g, redirect, render_template, url_for
# Flask：创建网站；g：请求储物盒；redirect：跳转；render_template：渲染模板；url_for：生成网址

import auth                             # 导入登录权限模块
from blueprints.admin import bp as admin_bp          # 管理员分区
from blueprints.auth_routes import bp as auth_bp     # 登录分区
from blueprints.student import bp as student_bp      # 学生分区
from blueprints.sync_api import syncapi                # 局域网同步接口
from blueprints.teacher import bp as teacher_bp      # 老师分区
from config import Config               # 导入配置表
from db import init_app as init_db     # 导入“注册数据库收尾”的函数

APP_TITLE = "学情罗盘-学生成绩管理系统"   # 网站标题，所有页面共用


def _ensure_secret_key(app):
    """确保网站有一个会话加密密钥：优先用配置里的，没有就从本地文件读，
    再没有就新造一个随机密钥并存盘（保证重启后登录状态不失效）。"""
    if app.config.get("SECRET_KEY"):   # 配置里已有密钥，直接用
        return
    key_path = Path(app.instance_path) / "secret_key"   # 密钥文件路径
    if key_path.exists():              # 本地已有密钥文件，读出来用
        app.config["SECRET_KEY"] = key_path.read_text(encoding="utf-8").strip()
    else:
        key = secrets.token_hex(32)    # 新造一个 64 位随机密钥
        key_path.write_text(key, encoding="utf-8")   # 存到本地文件
        app.config["SECRET_KEY"] = key


def create_app(test_config=None):
    """创建并装好一个网站对象（工厂函数）。test_config 是测试时可临时覆盖的配置。"""
    # 创建 Flask 网站，instance 目录相对本文件
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)     # 把配置表加载进网站
    if test_config:                   # 有测试配置就覆盖上去
        app.config.update(test_config)

    # 确保 instance 目录和上传目录存在（不存在就创建）
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    _ensure_secret_key(app)           # 准备会话密钥

    init_db(app)                      # 注册“请求结束自动关数据库连接”
    auth.init_app(app)                # 注册登录加载、防伪造检查等

    # 把各个分区挂到网站上，用户访问对应网址时由它们处理
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(student_bp)
    # 局域网自动同步的对端接口（手机连同一 WiFi 时直接调 /sync-api/*）
    app.register_blueprint(syncapi)

    @app.route("/")                   # 根路径“/”：打开网站首页时
    def index():
        if g.user:    # 已登录：按角色跳到各自的首页
            return redirect(url_for(f"{g.user['role']}.dashboard"))
        return redirect(url_for("auth.login"))   # 没登录：跳到登录页

    # ---- 下面是几个“模板过滤器”：网页模板显示数字前先按这里的格式处理 ----

    @app.template_filter("score")
    def score_filter(value):
        """成绩显示成一位小数（如 85.5）；空值显示短横。"""
        if value is None or value == "":
            return "—"
        try:
            return f"{float(value):.1f}"
        except (TypeError, ValueError):   # 转不成数字就原样返回
            return value

    @app.template_filter("pct")
    def pct_filter(value):
        """百分比显示（如 85.5%）；空值显示短横。"""
        if value is None or value == "":
            return "—"
        try:
            return f"{float(value):.1f}%"
        except (TypeError, ValueError):
            return value

    @app.template_filter("num")
    def num_filter(value):
        """普通数字显示，去掉多余的小数点尾巴；空值显示短横。"""
        if value is None or value == "":
            return "—"
        try:
            number = float(value)
        except (TypeError, ValueError):
            return value
        return f"{number:g}"

    @app.template_filter("rate")
    def rate_filter(score, full_score):
        """得分率（百分比）：得分 ÷ 满分 ×100，保留一位小数。
        单独写在这里，是为了避免模板里小数（Decimal）和浮点数混算出错。"""
        if score is None or not full_score:
            return None
        try:
            return round(float(score) / float(full_score) * 100, 1)
        except (TypeError, ValueError, ZeroDivisionError):
            return None

    @app.template_filter("date_cn")
    def date_cn_filter(value):
        """日期格式化成 年-月-日（如 2026-09-25）。"""
        if isinstance(value, (date, datetime)):
            return value.strftime("%Y-%m-%d")
        return value or ""

    @app.template_filter("datetime_cn")
    def datetime_cn_filter(value):
        """日期时间格式化成 年-月-日 时:分（如 2026-09-25 14:30）。"""
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M")
        return date_cn_filter(value)

    @app.context_processor
    def inject_globals():
        """把“当前登录用户”和“网站标题”自动塞给所有页面模板，
        这样每个页面都能直接用 current_user、app_title。"""
        return {
            "current_user": g.get("user"),
            "app_title": APP_TITLE,
        }

    def render_error(code, message):
        """统一渲染出错页面：把错误码和提示文字交给错误模板。"""
        return render_template("errors/error.html", code=code, message=message), code

    # ---- 下面是各种 HTTP 错误码的处理页面 ----
    @app.errorhandler(400)
    def handle_400(error):
        return render_error(400, getattr(error, "description", "请求无效"))

    @app.errorhandler(403)
    def handle_403(error):
        return render_error(403, getattr(error, "description", "没有访问权限"))

    @app.errorhandler(404)
    def handle_404(error):
        return render_error(404, "页面不存在或数据已被删除")

    @app.errorhandler(413)
    def handle_413(error):
        return render_error(413, "上传文件过大，请控制在 8MB 以内")

    @app.errorhandler(500)
    def handle_500(error):
        app.logger.exception("服务器内部错误")   # 把错误记进日志，方便排查
        return render_error(500, "服务器开小差了，请稍后重试或联系管理员")

    return app   # 返回装好的网站对象


# 模块被导入时就创建好网站对象，供 run.py 使用
app = create_app()


if __name__ == "__main__":
    # 直接运行本文件时启动（一般由 run.py 统一启动，这里是备用）
    app.run(host="127.0.0.1", port=5000, debug=True)

#====================================================================
# 文件 23：luopan\auth.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\auth.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“登录与权限管家”。负责：判断当前是谁登录了、这个账号是什么角色、
# 有没有资格访问某个页面、登录密码校验、修改密码、以及表单防伪造（CSRF）。
# ============================================================

import hmac                       # hmac：安全比较工具，用来逐字符比对两个令牌（防止计时泄露）
import secrets                    # secrets：生成随机数工具，用来造防伪造令牌
from functools import wraps       # wraps：保留被装饰函数的原名，不影响路由识别

from flask import abort, flash, g, redirect, request, session, url_for
# abort：直接返回错误状态码；flash：在页面弹提示；g：请求临时储物盒；
# redirect：跳转到别的页面；request：读取浏览器发来的请求；
# session：保存登录状态的小本子；url_for：按路由名生成网址
from werkzeug.security import check_password_hash, generate_password_hash
# check_password_hash：比对密码哈希；generate_password_hash：给密码加密成哈希

from db import query_one          # 从 db.py 导入“查一条记录”的函数


def load_logged_in_user() -> None:
    """每次请求前自动执行：从登录小本子里取出用户编号，去数据库把这个用户的信息查出来，
    放进 g.user，供后面的页面使用。查不到或账号被停用就清空登录状态。"""
    if request.endpoint == "static":   # 访问静态资源（图片、CSS、JS）时不用查，直接跳过
        return
    user_id = session.get("user_id")   # 从登录小本子里拿当前用户编号
    g.user = None                      # 先默认“没登录”
    if not user_id:                    # 小本子里没有编号，说明没登录，直接返回
        return
    # 去 users 表查这个用户：基本信息，以及他是不是某班的班主任（带出所带班级名）
    user = query_one(
        """SELECT u.id, u.username, u.real_name, u.role, u.is_active,
                  (SELECT c.name FROM classes c WHERE c.head_teacher_id = u.id) AS head_class
           FROM users u WHERE u.id = %s""",
        (user_id,),
    )
    if user and user["is_active"]:      # 查到了，且账号是启用状态
        g.user = user                  # 把用户信息存进储物盒，页面就能用了
    else:
        session.clear()                # 查不到或被停用：清空登录状态，相当于强制下线


def csrf_token() -> str:
    """生成/取回一个防伪造令牌（CSRF token），每个浏览器登录后有自己的一份。"""
    token = session.get("_csrf_token")
    if not token:                       # 小本子里还没有，就新造一个随机令牌
        token = secrets.token_hex(16)
        session["_csrf_token"] = token
    return token


def csrf_protect() -> None:
    """每次收到表单提交（POST）时自动检查：表单里带的令牌必须和自己小本子里的一致，
    不一致就拒绝（防止别人伪造一个假表单来提交）。"""
    if request.method != "POST":       # 只有提交表单才检查，打开页面（GET）不查
        return
    # 局域网同步接口例外：它不带浏览器会话，改用「同步口令」校验（见 blueprints/sync_api.py）
    if request.blueprint == "syncapi":
        return
    # 从表单或请求头里取出对方带来的令牌
    sent = request.form.get("_csrf_token") or request.headers.get("X-CSRF-Token", "")
    expected = session.get("_csrf_token", "")      # 自己小本子里应有的令牌
    # 两边都要有，且用安全方式逐字符比对一致；否则判定为伪造，返回 400 错误
    if not expected or not sent or not hmac.compare_digest(sent, expected):
        abort(400, description="表单已过期或来源校验失败，请刷新页面后重试。")


def init_app(app) -> None:
    """把上面几个“每次请求前后自动执行”的函数注册给网站。"""
    app.before_request(load_logged_in_user)   # 请求进来先加载当前用户
    app.before_request(csrf_protect)         # 再做表单防伪造检查
    app.jinja_env.globals["csrf_token"] = csrf_token  # 让网页模板里能直接调用 csrf_token()


def login_required(view):
    """装饰器：给某个页面加“必须登录才能看”的门槛。没登录就跳到登录页。"""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:   # 没登录
            # 跳到登录页，并把当前要去的地址带过去，登录成功后再跳回来
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)   # 已登录，正常执行原页面函数
    return wrapped


def role_required(*roles):
    """装饰器：给页面加“指定角色才能看”的门槛（比如只有管理员能进）。

    用法：@role_required("admin")，括号里可写多个允许的角色。
    """
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:   # 没登录：先去登录
                return redirect(url_for("auth.login", next=request.full_path))
            # 登录了但角色不在允许名单里：返回 403 无权访问
            if g.user["role"] not in roles:
                abort(403, description="当前账号无权访问该页面。")
            return view(*args, **kwargs)
        return wrapped
    return decorator


def verify_password(user_id: int, password: str) -> bool:
    """校验某个用户输入的密码对不对：从库里取出加密哈希，和输入密码比对。"""
    row = query_one("SELECT password_hash FROM users WHERE id = %s", (user_id,))
    # 查到记录且哈希比对通过就返回 True
    return bool(row and check_password_hash(row["password_hash"], password))


def update_password(user_id: int, new_password: str) -> None:
    """给指定用户设置新密码：先把新密码加密成哈希，再写回数据库。"""
    from db import execute   # 延迟导入，避免循环引用
    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (generate_password_hash(new_password), user_id),
    )


def flash_error(message: str) -> None:
    """在页面上弹一条红色错误提示。"""
    flash(message, "danger")


def flash_success(message: str) -> None:
    """在页面上弹一条绿色成功提示。"""
    flash(message, "success")

#====================================================================
# 文件 24：luopan\blueprints\__init__.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\blueprints\__init__.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这里定义了网站的“四个分区（蓝图）”。蓝图可以理解成把不同角色的页面
# 分到不同文件夹里管理：登录区、管理员区、老师区、学生区。
# 每个蓝图前面还带一段网址前缀，比如 /admin 开头就是管理员区。
# ============================================================

from flask import Blueprint   # Blueprint：Flask 的“分区”工具，用来把一组页面归到一起

# 登录区：网址不带前缀（/login、/logout、/password）
auth_bp = Blueprint("auth", __name__)
# 管理员区：所有网址都以 /admin 开头
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
# 老师区：所有网址都以 /teacher 开头
teacher_bp = Blueprint("teacher", __name__, url_prefix="/teacher")
# 学生区：所有网址都以 /student 开头
student_bp = Blueprint("student", __name__, url_prefix="/student")

#====================================================================
# 文件 25：luopan\blueprints\admin.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\blueprints\admin.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“教务管理员端”的路由文件。管理员在这里管理班级、教师、学生、
# 考试等基础档案：新增、编辑、删除、重置密码、批量导入。
# 每个 @bp.route 对应一个网址，函数名就是这个网址要做的事。
# ============================================================
"""管理员（教务）端：班级、教师、学生、考试管理。"""
import re
from datetime import datetime

import pymysql
from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.security import generate_password_hash

from db import execute, query_all, query_one, transaction
from services import (
    admin_counts,
    get_class,
    get_subjects,
    get_teacher,
    get_teacher_assignments,
    list_classes,
    list_exams_with_counts,
    list_majors,
    list_students,
    list_teachers,
)

bp = Blueprint("admin", __name__, url_prefix="/admin")

DEFAULT_PASSWORD = "123456"
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")


@bp.before_request
def require_admin():
    """访问管理员页面前先校验：未登录跳登录页，非管理员账号拒绝访问。"""
    if g.user is None:
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] != "admin":
        abort(403, description="只有教务管理员可以访问该页面。")


def _recent_imports(limit=6):
    """取最近若干条成绩导入记录，供首页展示。"""
    return query_all(
        """SELECT il.*, e.name AS exam_name, c.name AS class_name,
                  s.name AS subject_name, u.real_name AS teacher_name
           FROM import_logs il
           JOIN exams e ON e.id = il.exam_id
           JOIN classes c ON c.id = il.class_id
           LEFT JOIN subjects s ON s.id = il.subject_id
           JOIN users u ON u.id = il.teacher_id
           ORDER BY il.created_at DESC, il.id DESC
           LIMIT %s""",
        (limit,),
    )


@bp.route("/")
def dashboard():
    """教务管理员首页：各类账号/考试/成绩数量概览与最近动态。"""
    return render_template(
        "admin/dashboard.html",
        counts=admin_counts(),
        exams=list_exams_with_counts()[:4],
        classes=list_classes(),
        imports=_recent_imports(),
    )


# --------------------------------------------------------------------------
# 班级
# --------------------------------------------------------------------------
@bp.route("/classes")
def classes():
    """班级管理列表：查看、新增、编辑、删除班级。"""
    return render_template("admin/classes.html", classes=list_classes(), teachers=list_teachers())


def _class_form_values():
    """读取并整理班级新增/编辑表单提交的各项值。"""
    return {
        "name": request.form.get("name", "").strip(),
        "grade": request.form.get("grade", "").strip(),
        "major": request.form.get("major", "").strip(),
        "head_teacher_id": request.form.get("head_teacher_id", "").strip(),
        "allow_student_view": 1 if request.form.get("allow_student_view") else 0,
    }


def _validate_class(values, class_id=None):
    """校验班级表单是否合法（名称、专业、年级等），返回错误提示。"""
    errors = []
    if not values["name"]:
        errors.append("班级名称不能为空")
    elif len(values["name"]) > 80:
        errors.append("班级名称不能超过 80 个字符")

    if not values["major"]:
        errors.append("专业不能为空；专业用于阶段排名与专业平均分统计")
    elif len(values["major"]) > 50:
        errors.append("专业名称不能超过 50 个字符")

    if not values["grade"]:
        errors.append("年级不能为空；年级用于区分不同年级的专业阶段")

    head_id = values["head_teacher_id"] or None
    if head_id:
        try:
            head_id = int(head_id)
        except ValueError:
            errors.append("班主任选择无效")
            head_id = None
    values["head_teacher_id"] = head_id

    if head_id:
        if not get_teacher(head_id):
            errors.append("所选班主任不存在")
        else:
            conflict = query_one(
                "SELECT name FROM classes WHERE head_teacher_id = %s AND id <> %s",
                (head_id, class_id or 0),
            )
            if conflict:
                errors.append(f"该教师已经是“{conflict['name']}”的班主任，一个教师只能担任一个班的班主任")

    duplicate = query_one(
        "SELECT id FROM classes WHERE name = %s AND id <> %s",
        (values["name"], class_id or 0),
    )
    if duplicate:
        errors.append("班级名称已存在")
    return errors


@bp.route("/classes/new", methods=["GET", "POST"])
def class_new():
    """新增一个班级（GET 显示表单，POST 保存）。"""
    values = {"name": "", "grade": "", "major": "", "head_teacher_id": "", "allow_student_view": 0}
    if request.method == "POST":
        values = _class_form_values()
        errors = _validate_class(values)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                """INSERT INTO classes (name, grade, major, head_teacher_id, allow_student_view)
                   VALUES (%s, %s, %s, %s, %s)""",
                (
                    values["name"],
                    values["grade"],
                    values["major"],
                    values["head_teacher_id"],
                    values["allow_student_view"],
                ),
            )
            flash(f"班级“{values['name']}”创建成功", "success")
            return redirect(url_for("admin.classes"))
    return render_template(
        "admin/class_form.html",
        values=values,
        teachers=list_teachers(),
        majors=list_majors(),
        class_row=None,
    )


@bp.route("/classes/<int:class_id>/edit", methods=["GET", "POST"])
def class_edit(class_id):
    """修改某个班级的信息。"""
    class_row = get_class(class_id)
    if not class_row:
        abort(404)
    values = {
        "name": class_row["name"],
        "grade": class_row["grade"],
        "major": class_row["major"],
        "head_teacher_id": class_row["head_teacher_id"] or "",
        "allow_student_view": class_row["allow_student_view"],
    }
    if request.method == "POST":
        values = _class_form_values()
        errors = _validate_class(values, class_id)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                """UPDATE classes SET name = %s, grade = %s, major = %s, head_teacher_id = %s,
                          allow_student_view = %s WHERE id = %s""",
                (
                    values["name"],
                    values["grade"],
                    values["major"],
                    values["head_teacher_id"],
                    values["allow_student_view"],
                    class_id,
                ),
            )
            flash("班级信息已更新", "success")
            return redirect(url_for("admin.classes"))
    return render_template(
        "admin/class_form.html",
        values=values,
        teachers=list_teachers(),
        majors=list_majors(),
        class_row=class_row,
    )


@bp.route("/classes/<int:class_id>/delete", methods=["POST"])
def class_delete(class_id):
    """删除指定班级（POST 请求）。"""
    class_row = get_class(class_id)
    if not class_row:
        abort(404)
    count = query_one("SELECT COUNT(*) AS n FROM students WHERE class_id = %s", (class_id,))["n"]
    if count:
        flash(f"该班还有 {count} 名学生，不能删除。请先处理学生数据。", "danger")
    else:
        execute("DELETE FROM classes WHERE id = %s", (class_id,))
        flash("班级已删除", "success")
    return redirect(url_for("admin.classes"))


# --------------------------------------------------------------------------
# 教师
# --------------------------------------------------------------------------
@bp.route("/teachers")
def teachers():
    """教师账号列表页。"""
    rows = list_teachers()
    for row in rows:
        row["assignments"] = get_teacher_assignments(row["id"])
    return render_template("admin/teachers.html", teachers=rows)


@bp.route("/teachers/new", methods=["GET", "POST"])
def teacher_new():
    """新建教师账号。"""
    values = {"username": "", "real_name": ""}
    if request.method == "POST":
        values["username"] = request.form.get("username", "").strip()
        values["real_name"] = request.form.get("real_name", "").strip()
        errors = []
        if not USERNAME_RE.match(values["username"]):
            errors.append("登录账号需为 3~30 位字母、数字或下划线")
        if not values["real_name"]:
            errors.append("教师姓名不能为空")
        if query_one("SELECT id FROM users WHERE username = %s", (values["username"],)):
            errors.append("该登录账号已被使用")
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            teacher_id = execute(
                """INSERT INTO users (username, password_hash, real_name, role)
                   VALUES (%s, %s, %s, 'teacher')""",
                (values["username"], generate_password_hash(DEFAULT_PASSWORD), values["real_name"]),
            )
            flash(f"教师账号已创建，初始密码 {DEFAULT_PASSWORD}", "success")
            return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))
    return render_template("admin/teacher_form.html", values=values, teacher=None)


@bp.route("/teachers/<int:teacher_id>")
def teacher_detail(teacher_id):
    """查看某位教师的详情与任课安排。"""
    teacher = get_teacher(teacher_id)
    if not teacher:
        abort(404)
    head_class = query_one("SELECT id, name FROM classes WHERE head_teacher_id = %s", (teacher_id,))
    return render_template(
        "admin/teacher_detail.html",
        teacher=teacher,
        head_class=head_class,
        assignments=get_teacher_assignments(teacher_id),
        classes=list_classes(),
        subjects=get_subjects(),
    )


@bp.route("/teachers/<int:teacher_id>/edit", methods=["GET", "POST"])
def teacher_edit(teacher_id):
    """修改教师的基本信息。"""
    teacher = get_teacher(teacher_id)
    if not teacher:
        abort(404)
    values = {"username": teacher["username"], "real_name": teacher["real_name"]}
    if request.method == "POST":
        values["username"] = request.form.get("username", "").strip()
        values["real_name"] = request.form.get("real_name", "").strip()
        errors = []
        if not USERNAME_RE.match(values["username"]):
            errors.append("登录账号需为 3~30 位字母、数字或下划线")
        if not values["real_name"]:
            errors.append("教师姓名不能为空")
        if query_one(
            "SELECT id FROM users WHERE username = %s AND id <> %s",
            (values["username"], teacher_id),
        ):
            errors.append("该登录账号已被使用")
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                "UPDATE users SET username = %s, real_name = %s WHERE id = %s",
                (values["username"], values["real_name"], teacher_id),
            )
            flash("教师信息已更新", "success")
            return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))
    return render_template("admin/teacher_form.html", values=values, teacher=teacher)


@bp.route("/teachers/<int:teacher_id>/reset-password", methods=["POST"])
def teacher_reset_password(teacher_id):
    """管理员重置该教师的登录密码。"""
    if not get_teacher(teacher_id):
        abort(404)
    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (generate_password_hash(DEFAULT_PASSWORD), teacher_id),
    )
    flash(f"密码已重置为 {DEFAULT_PASSWORD}", "success")
    return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))


@bp.route("/teachers/<int:teacher_id>/assignments/add", methods=["POST"])
def assignment_add(teacher_id):
    """给某位教师添加一条“教某班某科”的任课安排。"""
    if not get_teacher(teacher_id):
        abort(404)
    try:
        class_id = int(request.form.get("class_id", ""))
        subject_id = int(request.form.get("subject_id", ""))
    except ValueError:
        flash("请选择班级和科目", "danger")
        return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))
    if not get_class(class_id) or not query_one("SELECT id FROM subjects WHERE id = %s", (subject_id,)):
        flash("班级或科目不存在", "danger")
    else:
        try:
            execute(
                """INSERT INTO teaching_assignments (teacher_id, class_id, subject_id)
                   VALUES (%s, %s, %s)""",
                (teacher_id, class_id, subject_id),
            )
            flash("任课关系已添加", "success")
        except pymysql.err.IntegrityError:
            flash("该任课关系已存在", "warning")
    return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))


@bp.route("/teachers/<int:teacher_id>/assignments/<int:assignment_id>/delete", methods=["POST"])
def assignment_delete(teacher_id, assignment_id):
    """删除教师的某条任课安排。"""
    execute(
        "DELETE FROM teaching_assignments WHERE id = %s AND teacher_id = %s",
        (assignment_id, teacher_id),
    )
    flash("任课关系已移除", "success")
    return redirect(url_for("admin.teacher_detail", teacher_id=teacher_id))


# --------------------------------------------------------------------------
# 学生
# --------------------------------------------------------------------------
@bp.route("/students")
def students():
    """学生账号列表页，支持按班级和姓名/学号筛选。"""
    class_id = request.args.get("class_id", type=int)
    keyword = request.args.get("q", "").strip()
    return render_template(
        "admin/students.html",
        students=list_students(class_id, keyword or None),
        classes=list_classes(),
        class_id=class_id,
        keyword=keyword,
    )


def _student_form_values():
    """读取并整理学生表单提交值。"""
    return {
        "student_no": request.form.get("student_no", "").strip(),
        "real_name": request.form.get("real_name", "").strip(),
        "class_id": request.form.get("class_id", "").strip(),
        "gender": request.form.get("gender", "未知"),
    }


def _validate_student(values, student_id=None, user_id=None):
    """校验学生表单（学号、姓名、班级等），返回错误提示。"""
    errors = []
    if not values["student_no"]:
        errors.append("学号不能为空")
    elif len(values["student_no"]) > 30:
        errors.append("学号不能超过 30 个字符")
    if not values["real_name"]:
        errors.append("姓名不能为空")
    try:
        values["class_id"] = int(values["class_id"])
    except (TypeError, ValueError):
        values["class_id"] = None
        errors.append("请选择班级")
    if values["gender"] not in ("男", "女", "未知"):
        values["gender"] = "未知"
    if values["class_id"] and not get_class(values["class_id"]):
        errors.append("班级不存在")

    duplicate_no = query_one(
        "SELECT id FROM students WHERE student_no = %s AND id <> %s",
        (values["student_no"], student_id or 0),
    )
    if duplicate_no:
        errors.append("该学号已存在")
    duplicate_user = query_one(
        "SELECT id FROM users WHERE username = %s AND id <> %s",
        (values["student_no"], user_id or 0),
    )
    if duplicate_user:
        errors.append("该学号已被其他账号使用")
    return errors


@bp.route("/students/new", methods=["GET", "POST"])
def student_new():
    """新建学生账号。"""
    values = {"student_no": "", "real_name": "", "class_id": request.args.get("class_id", ""), "gender": "未知"}
    if request.method == "POST":
        values = _student_form_values()
        errors = _validate_student(values)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            try:
                with transaction() as cursor:
                    cursor.execute(
                        """INSERT INTO users (username, password_hash, real_name, role)
                           VALUES (%s, %s, %s, 'student')""",
                        (values["student_no"], generate_password_hash(DEFAULT_PASSWORD), values["real_name"]),
                    )
                    user_id = cursor.lastrowid
                    cursor.execute(
                        """INSERT INTO students (user_id, student_no, class_id, gender)
                           VALUES (%s, %s, %s, %s)""",
                        (user_id, values["student_no"], values["class_id"], values["gender"]),
                    )
            except pymysql.err.IntegrityError:
                flash("学号或账号已存在，请检查后重试", "danger")
            else:
                flash(f"学生账号已创建，初始密码 {DEFAULT_PASSWORD}", "success")
                return redirect(url_for("admin.students", class_id=values["class_id"]))
    return render_template(
        "admin/student_form.html", values=values, classes=list_classes(), student=None
    )


@bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
def student_edit(student_id):
    """修改某个学生的信息。"""
    student = query_one("SELECT * FROM students WHERE id = %s", (student_id,))
    if not student:
        abort(404)
    user = query_one("SELECT * FROM users WHERE id = %s", (student["user_id"],))
    values = {
        "student_no": student["student_no"],
        "real_name": user["real_name"],
        "class_id": student["class_id"],
        "gender": student["gender"],
    }
    if request.method == "POST":
        values = _student_form_values()
        errors = _validate_student(values, student_id, student["user_id"])
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            try:
                with transaction() as cursor:
                    cursor.execute(
                        "UPDATE users SET username = %s, real_name = %s WHERE id = %s",
                        (values["student_no"], values["real_name"], student["user_id"]),
                    )
                    cursor.execute(
                        """UPDATE students SET student_no = %s, class_id = %s, gender = %s
                           WHERE id = %s""",
                        (values["student_no"], values["class_id"], values["gender"], student_id),
                    )
            except pymysql.err.IntegrityError:
                flash("学号已被使用，请检查后重试", "danger")
            else:
                flash("学生信息已更新", "success")
                return redirect(url_for("admin.students", class_id=values["class_id"]))
    return render_template(
        "admin/student_form.html", values=values, classes=list_classes(), student=student
    )


@bp.route("/students/<int:student_id>/reset-password", methods=["POST"])
def student_reset_password(student_id):
    """管理员重置该学生的登录密码。"""
    student = query_one("SELECT user_id FROM students WHERE id = %s", (student_id,))
    if not student:
        abort(404)
    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (generate_password_hash(DEFAULT_PASSWORD), student["user_id"]),
    )
    flash(f"密码已重置为 {DEFAULT_PASSWORD}", "success")
    return redirect(request.referrer or url_for("admin.students"))


@bp.route("/students/bulk", methods=["GET", "POST"])
def students_bulk():
    """批量新建/导入学生账号。"""
    classes = list_classes()
    class_id = request.values.get("class_id", "").strip()
    text = ""
    if request.method == "POST":
        text = request.form.get("rows", "")
        try:
            class_id_int = int(class_id)
        except ValueError:
            class_id_int = None
        if not class_id_int or not get_class(class_id_int):
            flash("请选择班级", "danger")
        else:
            records = []
            errors = []
            seen = set()
            for line_no, raw in enumerate(text.splitlines(), start=1):
                line = raw.strip()
                if not line:
                    continue
                parts = re.split(r"[\s,，\t]+", line)
                if len(parts) < 2:
                    errors.append(f"第 {line_no} 行格式错误，应为：学号 姓名 [性别]")
                    continue
                student_no, real_name = parts[0], parts[1]
                gender = parts[2] if len(parts) > 2 else "未知"
                if gender not in ("男", "女", "未知"):
                    gender = "未知"
                if student_no in seen:
                    errors.append(f"第 {line_no} 行学号 {student_no} 重复")
                    continue
                seen.add(student_no)
                records.append((student_no, real_name, gender))

            if not records and not errors:
                errors.append("请至少输入一行学生信息")

            if records:
                placeholders = ",".join(["%s"] * len(records))
                existing = query_all(
                    f"SELECT student_no FROM students WHERE student_no IN ({placeholders})",
                    tuple(r[0] for r in records),
                )
                existing_users = query_all(
                    f"SELECT username FROM users WHERE username IN ({placeholders})",
                    tuple(r[0] for r in records),
                )
                taken = {row["student_no"] for row in existing} | {row["username"] for row in existing_users}
                for student_no, _, _ in records:
                    if student_no in taken:
                        errors.append(f"学号 {student_no} 已存在")
                if len({r[0] for r in records}) != len(records):
                    errors.append("输入中存在重复学号")

            if errors:
                for error in errors[:10]:
                    flash(error, "danger")
                if len(errors) > 10:
                    flash(f"还有 {len(errors) - 10} 条错误未显示", "danger")
            else:
                password_hash = generate_password_hash(DEFAULT_PASSWORD)
                try:
                    with transaction() as cursor:
                        for student_no, real_name, gender in records:
                            cursor.execute(
                                """INSERT INTO users (username, password_hash, real_name, role)
                                   VALUES (%s, %s, %s, 'student')""",
                                (student_no, password_hash, real_name),
                            )
                            user_id = cursor.lastrowid
                            cursor.execute(
                                """INSERT INTO students (user_id, student_no, class_id, gender)
                                   VALUES (%s, %s, %s, %s)""",
                                (user_id, student_no, class_id_int, gender),
                            )
                except pymysql.err.IntegrityError:
                    flash("导入失败：存在重复学号，请刷新后重试", "danger")
                else:
                    flash(f"成功添加 {len(records)} 名学生，初始密码 {DEFAULT_PASSWORD}", "success")
                    return redirect(url_for("admin.students", class_id=class_id_int))

    return render_template(
        "admin/students_bulk.html", classes=classes, class_id=class_id, text=text
    )


# --------------------------------------------------------------------------
# 考试
# --------------------------------------------------------------------------
@bp.route("/exams")
def exams():
    """考试管理列表页。"""
    return render_template("admin/exams.html", exams=list_exams_with_counts())


def _exam_form_values():
    """读取并整理考试表单提交值。"""
    return {
        "name": request.form.get("name", "").strip(),
        "exam_date": request.form.get("exam_date", "").strip(),
        "term": request.form.get("term", "").strip(),
        "remark": request.form.get("remark", "").strip(),
    }


def _validate_exam(values, exam_id=None):
    """校验考试表单（名称、日期等），返回错误提示。"""
    errors = []
    if not values["name"]:
        errors.append("考试名称不能为空")
    try:
        datetime.strptime(values["exam_date"], "%Y-%m-%d")
    except ValueError:
        errors.append("考试日期格式应为 YYYY-MM-DD")
    if query_one(
        "SELECT id FROM exams WHERE name = %s AND exam_date = %s AND id <> %s",
        (values["name"], values["exam_date"], exam_id or 0),
    ):
        errors.append("同一天已存在同名考试")
    return errors


@bp.route("/exams/new", methods=["GET", "POST"])
def exam_new():
    """新增一场考试。"""
    values = {"name": "", "exam_date": datetime.now().strftime("%Y-%m-%d"), "term": "", "remark": ""}
    if request.method == "POST":
        values = _exam_form_values()
        errors = _validate_exam(values)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                """INSERT INTO exams (name, exam_date, term, remark, created_by)
                   VALUES (%s, %s, %s, %s, %s)""",
                (values["name"], values["exam_date"], values["term"], values["remark"], g.user["id"]),
            )
            flash("考试创建成功，教师现在可以录入成绩", "success")
            return redirect(url_for("admin.exams"))
    return render_template("admin/exam_form.html", values=values, exam=None)


@bp.route("/exams/<int:exam_id>/edit", methods=["GET", "POST"])
def exam_edit(exam_id):
    """修改某场考试的信息。"""
    exam = query_one("SELECT * FROM exams WHERE id = %s", (exam_id,))
    if not exam:
        abort(404)
    values = {
        "name": exam["name"],
        "exam_date": exam["exam_date"].strftime("%Y-%m-%d"),
        "term": exam["term"] or "",
        "remark": exam["remark"] or "",
    }
    if request.method == "POST":
        values = _exam_form_values()
        errors = _validate_exam(values, exam_id)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            execute(
                """UPDATE exams SET name = %s, exam_date = %s, term = %s, remark = %s
                   WHERE id = %s""",
                (values["name"], values["exam_date"], values["term"], values["remark"], exam_id),
            )
            flash("考试信息已更新", "success")
            return redirect(url_for("admin.exams"))
    return render_template("admin/exam_form.html", values=values, exam=exam)


@bp.route("/exams/<int:exam_id>/delete", methods=["POST"])
def exam_delete(exam_id):
    """删除指定考试（POST 请求）。"""
    exam = query_one("SELECT name FROM exams WHERE id = %s", (exam_id,))
    if not exam:
        abort(404)
    count = query_one("SELECT COUNT(*) AS n FROM scores WHERE exam_id = %s", (exam_id,))["n"]
    execute("DELETE FROM exams WHERE id = %s", (exam_id,))
    flash(f"考试“{exam['name']}”及其 {count} 条成绩已删除", "success")
    return redirect(url_for("admin.exams"))

#====================================================================
# 文件 26：luopan\blueprints\auth_routes.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\blueprints\auth_routes.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“登录/退出/改密码”三个页面的具体处理逻辑。
# 用户在登录框输入账号密码点登录，就是由这里核对并放行；退出登录、
# 修改密码也都在这个文件里。
# ============================================================

from flask import (
    Blueprint,      # 分区工具
    flash,          # 页面弹提示
    g,              # 请求临时储物盒（存当前登录用户）
    redirect,       # 跳转页面
    render_template,# 渲染网页模板
    request,        # 读取浏览器发来的表单和网址参数
    session,        # 登录状态小本子
    url_for,        # 按路由名生成网址
)

from auth import (
    login_required,    # “必须登录”装饰器
    update_password,   # 修改密码函数
    verify_password,   # 校验旧密码函数
)
from comment_ai import (
    PROVIDERS,
    clear_ai_config,
    describe_ai_config,
    save_ai_config,
    verify_key,
)
from db import query_one                      # 查一条记录
from werkzeug.security import check_password_hash  # 比对密码哈希

bp = Blueprint("auth", __name__)   # 注册成登录区蓝图


def _apply_ai_settings(form, user):
    """登录成功后处理登录页的“AI 评语接入”控件。

    返回 [(提示类型, 提示文字)]，由调用方 flash 出去。
    规则：留空=不改动；勾选“清除”=删配置；只有教师/管理员能保存；
    Key 必须先通过一次真实请求验证成功才落盘，避免答辩现场存进坏 Key。
    """
    messages = []

    if form.get("ai_clear"):
        clear_ai_config()
        messages.append(("info", "已清除保存的 API Key，评语将使用本地规则引擎"))
        return messages

    api_key = (form.get("ai_api_key") or "").strip()
    if not api_key:
        return messages     # 没填就保持原样，不动现有配置

    if user["role"] not in ("admin", "teacher"):
        messages.append(("warning", "学生账号不能修改 AI 接入配置，请用教师或管理员账号登录后设置"))
        return messages

    provider = form.get("ai_provider") or "deepseek"
    if provider not in PROVIDERS:
        provider = "custom"
    preset = PROVIDERS[provider]
    base_url = (form.get("ai_base_url") or preset["base_url"]).strip()
    model = (form.get("ai_model") or preset["model"]).strip()

    ok, reason = verify_key(api_key, base_url, model)
    if not ok:
        messages.append(("danger", "AI 未接入：%s。（Key 没有保存，可修正后重新登录）" % reason))
        return messages

    save_ai_config({
        "provider": provider,
        "provider_label": preset["label"],
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
        "enabled": form.get("ai_enabled") == "1",
    })
    messages.append((
        "success",
        "AI 已接入（%s / %s，Key %s）：点“AI 生成评语”时优先使用在线模型，失败自动降级规则引擎"
        % (preset["label"], model, mask_tail(api_key)),
    ))
    return messages


def mask_tail(api_key):
    """提示里只露 Key 末尾 4 位。"""
    return "****" + api_key[-4:] if len(api_key) > 8 else "****"


def _safe_next(target):
    """判断“登录后要跳回的地址”是否安全：必须是以 / 开头的站内地址，
    且不能是 // 开头的外部网址（防止被人利用跳到钓鱼网站）。不安全就返回 None。"""
    return target if target and target.startswith("/") and not target.startswith("//") else None


@bp.route("/login", methods=["GET", "POST"])
def login():
    """登录页：打开页面（GET）显示登录框；提交表单（POST）核对账号密码。"""
    if g.user:   # 已经登录了，就直接跳到对应角色的首页，不用再登
        return redirect(url_for(f"{g.user['role']}.dashboard"))

    if request.method == "POST":   # 用户点了“登录”按钮，提交了表单
        username = request.form.get("username", "").strip()   # 取出账号，去掉空格
        password = request.form.get("password", "")          # 取出密码
        # 按账号去数据库查这个用户（含密码哈希、是否启用）
        user = query_one(
            "SELECT id, username, real_name, role, password_hash, is_active FROM users WHERE username = %s",
            (username,),
        )
        # 条件齐全：查到用户、账号启用、密码哈希比对通过
        if user and user["is_active"] and check_password_hash(user["password_hash"], password):
            session.clear()                       # 先清空旧登录状态
            session["user_id"] = user["id"]       # 把用户编号写进小本子，表示已登录
            # 按角色取一个中文称呼，用于欢迎提示
            role_label = {"admin": "管理员", "teacher": "老师", "student": "同学"}.get(user["role"], "")
            flash(f"欢迎回来，{user['real_name']}（{role_label}）", "success")
            # 处理登录页填写的 AI 接入信息（留空则不改动已有配置）
            for category, message in _apply_ai_settings(request.form, user):
                flash(message, category)
            # 取出“登录后要跳回的地址”，安全才跳
            target = _safe_next(request.args.get("next") or request.form.get("next"))
            if target:
                return redirect(target)
            # 没有指定地址，就跳到该角色自己的首页
            return redirect(url_for(f"{user['role']}.dashboard"))
        # 账号或密码不对：弹错误提示，停留在登录页
        flash("账号或密码错误，请重新输入", "danger")

    # GET 或登录失败后，渲染登录框页面，并把要跳回的地址传给模板
    return render_template(
        "auth/login.html",
        next=_safe_next(request.args.get("next")),
        ai_status=describe_ai_config(),
        providers=PROVIDERS,
    )


@bp.route("/logout", methods=["POST"])
def logout():
    """退出登录：清空小本子里的登录状态，跳回登录页。"""
    session.clear()
    flash("已安全退出登录", "info")
    return redirect(url_for("auth.login"))


@bp.route("/password", methods=["GET", "POST"])
@login_required   # 必须登录才能访问改密码页
def change_password():
    """修改密码页：检查旧密码、新密码长度、两次输入是否一致，通过后保存新密码。"""
    if request.method == "POST":   # 提交了改密码表单
        old_password = request.form.get("old_password", "")       # 原密码
        new_password = request.form.get("new_password", "")       # 新密码
        confirm_password = request.form.get("confirm_password", "")  # 确认新密码

        if not verify_password(g.user["id"], old_password):
            flash("原密码不正确", "danger")                        # 原密码不对
        elif len(new_password) < 6:
            flash("新密码至少 6 位", "danger")                    # 新密码太短
        elif new_password != confirm_password:
            flash("两次输入的新密码不一致", "danger")              # 两次输入对不上
        elif new_password == old_password:
            flash("新密码不能与原密码相同", "warning")             # 新密码不能和旧的一样
        else:
            update_password(g.user["id"], new_password)          # 全部通过：保存新密码
            flash("密码修改成功，下次请使用新密码登录", "success")
            return redirect(url_for(f"{g.user['role']}.dashboard"))

    # GET 或校验未通过：渲染改密码页面
    return render_template("auth/change_password.html")

#====================================================================
# 文件 27：luopan\blueprints\student.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\blueprints\student.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“学生端页面”的路由文件。学生登录后访问的页面都在这里：
# 个人成绩主页（雷达图 + 趋势图）、历次考试列表、单次考试详情、
# 以及班主任开放后的班级成绩榜。每个 @bp.route 对应一个网址。
# ============================================================

"""学生端：个人成绩、趋势图、雷达图，以及班主任开放后的班级成绩。"""
from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from db import query_one
from services import (
    class_average_rates,
    class_matrix,
    get_class,
    get_exam,
    get_student_by_user,
    get_subjects,
    latest_exam,
    list_exams_desc,
    major_class_ranking,
    major_matrix,
    student_exam_data,
    student_history,
    student_major_data,
    student_trend_data,
    subject_rank,
    subject_stats,
    total_stats,
)

# 新建一个蓝图，网址前缀为 /student
bp = Blueprint("student", __name__, url_prefix="/student")


@bp.before_request
def require_student():
    """每次访问学生端页面前先检查：没登录就跳登录页；不是学生账号就拒绝。"""
    if g.user is None:
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] != "student":
        abort(403, description="只有学生账号可以访问该页面。")


def _current_student():
    """根据当前登录账号找到对应的学生记录，找不到就报错。"""
    student = get_student_by_user(g.user["id"])
    if not student:
        abort(403, description="当前账号没有关联学生信息，请联系教务。")
    return student


def _pick_exam(exam_id=None):
    """选择本次查看的考试：给了编号就按编号查，没给就默认取最新一场，并返回考试列表。"""
    exams = list_exams_desc()
    if exam_id:
        exam = get_exam(exam_id)
        if not exam:
            abort(404)
        return exam, exams
    return (exams[0] if exams else None), exams


@bp.route("/")
def dashboard():
    """学生主页：个人本次成绩雷达图、与班级/专业平均对比、历次趋势。"""
    student = _current_student()
    exam, exams = _pick_exam(request.args.get("exam_id", type=int))
    major = student.get("major") or ""
    major_grade = student.get("grade") or ""
    baseline = request.args.get("baseline") == "major"   # 是否以专业平均为对比基准
    data = None
    major_data = None
    history = []
    chart_payload = None
    if exam:
        data = student_exam_data(student["id"], exam["id"], student["class_id"])
        if major and major != "未设置":
            major_data = student_major_data(student["id"], exam["id"], major, major_grade)
        if baseline and not major_data:
            baseline = False
        if data:
            # 对比基准：专业平均或班级平均
            active_stats = major_data["stats"] if baseline else data["stats"]
            active_total = major_data["total"] if baseline else data["total"]
            baseline_label = "本年级专业平均" if baseline else "班级平均"
            own_rates = []
            compare_rates = []
            indicators = []
            subject_rates = []
            own_dist = {
                "absent": 0,
                "missing": 0,
                "bands": [0, 0, 0, 0],
                "total": len(data["matrix"]["subjects"]),
                "centerLabel": "科目",
                "unit": "科",
            }
            # 逐科目算“我的得分率”，并按得分率归入四档
            for subject in data["matrix"]["subjects"]:
                indicators.append(subject["name"])
                item = data["student"]["scores"][subject["id"]]
                full_score = float(subject["full_score"])
                if item["recorded"] and not item["absent"]:
                    rate_pct = round(float(item["score"]) / full_score * 100, 1)
                    own_rates.append(rate_pct)
                    subject_rates.append({"name": subject["name"], "rate": rate_pct})
                    rate = float(item["score"]) / full_score
                    if rate < 0.60:
                        own_dist["bands"][0] += 1
                    elif rate < 0.80:
                        own_dist["bands"][1] += 1
                    elif rate < 0.90:
                        own_dist["bands"][2] += 1
                    else:
                        own_dist["bands"][3] += 1
                else:
                    own_rates.append(0)
                    subject_rates.append({"name": subject["name"], "rate": 0})
                    if item["recorded"] and item["absent"]:
                        own_dist["absent"] += 1
                    else:
                        own_dist["missing"] += 1
                stat = active_stats[subject["id"]]
                compare_rates.append(round((stat["average"] or 0) / full_score * 100, 1))
            trend = student_trend_data(student["id"], student["class_id"], major=major or None, grade=major_grade)
            if baseline:
                for subject in trend["subjects"]:
                    subject["average"] = subject.get("major_average") or []
                trend["total"]["average"] = trend["total"].get("major_average") or []
            subject_rates.sort(key=lambda item: item["rate"], reverse=True)
            # 把雷达图、分布图、各科得分率、趋势图打包交给模板
            chart_payload = {
                "radar": {
                    "indicators": indicators,
                    "series": [
                        {"name": "我的得分率", "values": own_rates},
                        {"name": baseline_label, "values": compare_rates},
                    ],
                },
                "own_distribution": own_dist,
                "subject_rates": subject_rates,
                "trend": trend,
                "baseline": "major" if baseline else "class",
            }
        history = student_history(student["id"], student["class_id"], major=major or None, grade=major_grade)
    # 本场考试的班主任评语（表 student_remarks；只展示“已通过审批”的，草稿不可见）
    remark = None
    if exam:
        remark = query_one(
            "SELECT tag, comment FROM student_remarks"
            " WHERE student_id = %s AND exam_id = %s AND review_status = '已通过'",
            (student["id"], exam["id"]),
        )
    return render_template(
        "student/dashboard.html",
        student=student,
        exam=exam,
        exams=exams,
        data=data,
        remark=remark,
        major_data=major_data,
        major_name=major,
        major_grade=major_grade,
        major_rank=major_data["student"]["rank"] if major_data else None,
        baseline="major" if baseline else "class",
        baseline_label="本年级专业平均" if baseline else "班级平均",
        active_total=major_data["total"] if baseline and major_data else (data["total"] if data else None),
        history=history[-5:],
        chart_payload=chart_payload,
    )


@bp.route("/exams")
def exams():
    """历次考试列表页：展示本人每次考试的成绩与班级平均。"""
    student = _current_student()
    history = student_history(
        student["id"], student["class_id"],
        major=student.get("major") or None,
        grade=student.get("grade") or "",
    )
    return render_template(
        "student/exams.html",
        student=student,
        history=history,
        subjects=get_subjects(),
    )


@bp.route("/exams/<int:exam_id>")
def exam_detail(exam_id):
    """单次考试详情页：本人各科成绩与雷达图，对比班级或专业平均。"""
    student = _current_student()
    exam = get_exam(exam_id)
    if not exam:
        abort(404)
    data = student_exam_data(student["id"], exam_id, student["class_id"])
    if not data:
        abort(404)
    major = student.get("major") or ""
    major_grade = student.get("grade") or ""
    baseline = request.args.get("baseline") == "major"
    major_data = student_major_data(student["id"], exam_id, major, major_grade) if major and major != "未设置" else None
    if baseline and not major_data:
        baseline = False
    active_stats = major_data["stats"] if baseline else data["stats"]
    active_total = major_data["total"] if baseline else data["total"]
    baseline_label = "本年级专业平均" if baseline else "班级平均"
    # 组装雷达图：我的得分率 vs 对比基准得分率
    chart_payload = {
        "radar": {
            "indicators": [s["name"] for s in data["matrix"]["subjects"]],
            "series": [
                {
                    "name": "我的得分率",
                    "values": [
                        round(float(data["student"]["scores"][s["id"]]["score"]) / float(s["full_score"]) * 100, 1)
                        if data["student"]["scores"][s["id"]]["recorded"]
                        and not data["student"]["scores"][s["id"]]["absent"]
                        else 0
                        for s in data["matrix"]["subjects"]
                    ],
                },
                {
                    "name": baseline_label,
                    "values": [
                        round((active_stats[s["id"]]["average"] or 0) / float(s["full_score"]) * 100, 1)
                        for s in data["matrix"]["subjects"]
                    ],
                },
            ],
        }
    }
    return render_template(
        "student/exam_detail.html",
        student=student,
        exam=exam,
        data=data,
        stats=active_stats,
        total=active_total,
        major_data=major_data,
        major_name=major,
        major_grade=major_grade,
        major_rank=major_data["student"]["rank"] if major_data else None,
        baseline="major" if baseline else "class",
        baseline_label=baseline_label,
        subjects=data["matrix"]["subjects"],
        chart_payload=chart_payload,
    )


@bp.route("/class")
def class_view():
    """班级成绩页：班主任开放后学生可看本班榜单、分布与专业排名。"""
    student = _current_student()
    class_row = get_class(student["class_id"])
    # 只有学生端受 allow_student_view 控制；
    # 班主任/任课教师通过教师端路由查看，不受该开关影响。
    if not class_row["allow_student_view"]:
        return render_template("student/class_locked.html", student=student, class_row=class_row)

    exam, exams = _pick_exam(request.args.get("exam_id", type=int))
    if not exam:
        return render_template(
            "student/class_view.html",
            student=student,
            class_row=class_row,
            exam=None,
            exams=[],
            matrix=None,
            total=None,
            chart_payload=None,
        )

    matrix = class_matrix(student["class_id"], exam["id"])
    total = total_stats(matrix)
    major = class_row.get("major") or ""
    major_grade = class_row.get("grade") or ""
    major_data = None
    class_major_rank = None
    # 若有专业阶段，给每个学生补上专业名次，并算出本班在专业里的排名
    if major and major != "未设置":
        major_data = major_matrix(major, exam["id"], major_grade)
        major_lookup = {s["id"]: s for s in major_data["students"]}
        for row in matrix["students"]:
            stage = major_lookup.get(row["id"])
            row["major_rank"] = stage["rank"] if stage else None
        ranking = major_class_ranking(major, exam["id"], grade=major_grade)
        class_major_rank = next(
            (item["rank"] for item in ranking["rows"] if item["class_id"] == student["class_id"]),
            None,
        )
    # 七科齐全的学生按总分排好，供榜单打榜
    complete = sorted(
        [s for s in matrix["students"] if s["complete"]],
        key=lambda s: (s["rank"] or 9999, s["student_no"]),
    )
    # 逐科目准备分数段分布图数据
    distributions = []
    for subject in matrix["subjects"]:
        stat = subject_stats(matrix, subject["id"])
        distributions.append(
            {
                "id": f"class-dist-{subject['id']}",
                "title": f"{subject['name']}（满分 {float(subject['full_score']):g}）",
                "data": {
                    "absent": stat["distribution"]["absent"],
                    "missing": stat["distribution"]["missing"],
                    "bands": stat["distribution"]["bands"],
                    "total": stat["distribution"]["total"],
                },
            }
        )
    # 打包榜单、总分分布、各科分布、各科平均得分率
    chart_payload = {
        "ranking": {
            "names": [s["name"] for s in complete],
            "values": [s["total"] for s in complete],
        },
        "total_distribution": {
            "absent": total["distribution"]["absent"],
            "missing": total["distribution"]["missing"],
            "bands": total["distribution"]["bands"],
            "total": total["distribution"]["total"],
        },
        "distributions": distributions,
        "average_rates": class_average_rates(matrix),
    }
    ordered_students = sorted(
        matrix["students"],
        key=lambda s: (s["rank"] is None, s["rank"] or 0, s["student_no"]),
    )
    return render_template(
        "student/class_view.html",
        student=student,
        class_row=class_row,
        exam=exam,
        exams=exams,
        matrix=matrix,
        total=total,
        ordered_students=ordered_students,
        chart_payload=chart_payload,
        major_name=major,
        major_grade=major_grade,
        major_data=major_data,
        class_major_rank=class_major_rank,
    )

#====================================================================
# 文件 28：luopan\blueprints\sync_api.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\blueprints\sync_api.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 局域网自动同步的“对端接口”。手机连同一个 WiFi 时，直接调这几个接口：
#   GET  /sync-api/ping?token=xxx   测一下能不能连上电脑
#   GET  /sync-api/pull?token=xxx   把电脑端的数据包拉过去（手机合并到本地）
#   POST /sync-api/push             把手机端的数据包推过来（电脑合并）
# 这里不要求登录 Cookie（手机不是浏览器会话），改用「同步口令」校验：
#   口令写在 .env 的 SYNC_TOKEN 里，随便改一串别人猜不到的就安全了。
# 数据本身只有成绩和评语，不含账号密码。
# ============================================================

from flask import Blueprint, current_app, jsonify, request

from db import query_all, transaction
from sync_merge import build_package, merge_package

syncapi = Blueprint("syncapi", __name__, url_prefix="/sync-api")


def _token_ok(value):
    """校验口令：和配置里的一致才算通过。"""
    expected = current_app.config.get("SYNC_TOKEN") or ""
    return bool(expected) and value == expected


def _operator_id():
    """同步写入时用哪个账号记 updated_by：优先用配置里的同步账号，否则取第一个教师。"""
    row = query_all("SELECT id FROM users WHERE role = 'teacher' ORDER BY id LIMIT 1")
    return row[0]["id"] if row else None


@syncapi.get("/ping")
def ping():
    """连通性测试：手机点「测试连接」时先打这个。"""
    if not _token_ok(request.args.get("token", "")):
        return jsonify({"ok": False, "reason": "口令不对"}), 403
    return jsonify({"ok": True, "server": "luopan", "mode": "desktop"})


@syncapi.get("/pull")
def pull():
    """电脑把数据包交给手机（手机随后合并进本地 SQLite）。"""
    if not _token_ok(request.args.get("token", "")):
        return jsonify({"ok": False, "reason": "口令不对"}), 403
    return jsonify({"ok": True, "package": build_package(query_all, source="desktop")})


@syncapi.post("/push")
def push():
    """手机把数据包推给电脑，电脑合并进 MySQL，并把合并统计返回给手机显示。"""
    body = request.get_json(silent=True) or {}
    if not _token_ok(body.get("token", "")):
        return jsonify({"ok": False, "reason": "口令不对"}), 403
    try:
        result = merge_package(body.get("package") or {}, _operator_id(), query_all, transaction)
    except Exception as exc:              # noqa: BLE001
        current_app.logger.exception("局域网同步合并失败")
        return jsonify({"ok": False, "reason": str(exc)}), 400
    return jsonify({"ok": True, "result": result})

#====================================================================
# 文件 29：luopan\blueprints\teacher.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\blueprints\teacher.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“教师端页面”的路由文件。老师登录后看到的班级分析、Excel 成绩导入、
# 单科/单个学生成绩修改都由这里处理。每个 @bp.route 对应一个网址，
# 函数名就是这个网址要做的事；真正的统计数字都从 services.py 取。
# ============================================================
"""教师端：班级分析、Excel 导入、单科/整班成绩修改。"""
import json
import socket
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)

from comment_ai import build_summary, generate_comment, pick_tag
from db import execute, query_all, query_one, transaction
from sync_merge import build_package, merge_package
from excel_io import (
    allowed_file,
    build_template,
    parse_workbook,
    remove_file,
    save_upload,
)
from services import (
    class_average_rates,
    class_honors,
    class_matrix,
    class_remark_distribution,
    class_trend_data,
    class_students,
    date_str,
    filter_matrix_subjects,
    get_class,
    get_exam,
    get_subject,
    get_subjects,
    get_student,
    latest_exam,
    list_exams_desc,
    major_class_ranking,
    major_summary,
    major_trend_data,
    student_exam_data,
    student_history,
    student_major_data,
    student_trend_data,
    subject_rate_compare,
    subject_rank,
    subject_stats,
    teacher_recent_imports,
    teacher_scope,
    teacher_scopes,
    to_float,
    total_stats,
)

bp = Blueprint("teacher", __name__, url_prefix="/teacher")


@bp.before_request
def require_teacher():
    """访问教师页面前先校验：未登录跳登录页，非教师账号拒绝访问。"""
    if g.user is None:
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] != "teacher":
        abort(403, description="只有教师账号可以访问该页面。")


def _try_auto_sync():
    """手机端：如果配了电脑地址，保存完就在后台静默同步一次（失败不打扰用户）。"""
    if not current_app.config.get("LUOPAN_MOBILE"):
        return
    try:
        from sync_client import auto_sync_async
        auto_sync_async(g.user["id"])
    except Exception:            # noqa: BLE001
        current_app.logger.exception("启动自动同步失败（不影响本次保存）")


def _class_student_count(class_id):
    """统计某班在册（未停用）学生人数。"""
    row = query_one("SELECT COUNT(*) AS n FROM students WHERE class_id = %s AND status = 1", (class_id,))
    return row["n"] if row else 0


def _pick_exam(exam_id=None):
    """选定本次查看的考试：传了编号就按编号查，没传就默认取最新一场，同时返回考试列表。"""
    exams = list_exams_desc()
    if exam_id:
        exam = get_exam(exam_id)
        if not exam:
            abort(404)
        return exam, exams
    return (exams[0] if exams else None), exams


def _get_scope_or_403(class_id):
    """校验当前教师是否有权管理这个班，无权则直接拒绝访问。"""
    scope = teacher_scope(g.user["id"], class_id)
    if not scope:
        abort(403, description="你不负责这个班级，无法查看该班成绩。")
    return scope


@bp.route("/")
def dashboard():
    """教师主页：展示班主任所带班级卡片、任课班级入口和最近的成绩导入记录。"""
    scopes = teacher_scopes(g.user["id"])
    head_scopes = [s for s in scopes.values() if s["is_head"]]
    exam, exams = _pick_exam()
    head_cards = []
    for scope in head_scopes:
        class_row = get_class(scope["class_id"])
        card = {
            "scope": scope,
            "class_row": class_row,
            "student_count": _class_student_count(scope["class_id"]),
            "total": None,
        }
        if exam:
            matrix = class_matrix(scope["class_id"], exam["id"])
            card["total"] = total_stats(matrix)
        head_cards.append(card)

    # 班主任也可能兼任本班某科，任课列表要包含“班主任 + 任课”的情况
    teaching_scopes = [s for s in scopes.values() if s["subjects"]]
    return render_template(
        "teacher/dashboard.html",
        head_cards=head_cards,
        teaching_scopes=teaching_scopes,
        exam=exam,
        exams=exams,
        imports=teacher_recent_imports(g.user["id"]),
        class_count=len(scopes),
    )


@bp.route("/classes")
def classes():
    """“我负责的班级”列表页，班主任班级排在前面。"""
    scopes = teacher_scopes(g.user["id"])
    cards = []
    for scope in scopes.values():
        class_row = get_class(scope["class_id"])
        cards.append(
            {
                "scope": scope,
                "class_row": class_row,
                "student_count": _class_student_count(scope["class_id"]),
            }
        )
    cards.sort(key=lambda c: (not c["scope"]["is_head"], c["scope"]["class_name"]))
    return render_template("teacher/classes.html", cards=cards)


# --------------------------------------------------------------------------
# 班级分析
# --------------------------------------------------------------------------
def _distribution_payload(stat):
    """把统计结果里的分数段分布（缺考/未录入/四档人数）提取成统一结构。"""
    data = stat["distribution"]
    return {
        "absent": data["absent"],
        "missing": data["missing"],
        "bands": data["bands"],
        "total": data["total"],
    }


def _chart_payload(scope, matrix, exam_id):
    """汇总班级分析要用的全部图表数据：各科分布、雷达图、排名、趋势、标签与荣誉。"""
    is_head = scope["is_head"]
    visible_ids = [s["id"] for s in matrix["subjects"]]
    stats = [subject_stats(matrix, sid) for sid in visible_ids]
    total = total_stats(matrix) if is_head else None

    distributions = []
    for stat in stats:
        subject = stat["subject"]
        distributions.append(
            {
                "id": f"dist-{subject['id']}",
                "title": f"{subject['name']}（满分 {float(subject['full_score']):g}）",
                "data": _distribution_payload(stat),
            }
        )

    radar = None
    if is_head:
        rates = class_average_rates(matrix)
        radar = {
            "indicators": [s["name"] for s in matrix["subjects"]],
            "series": [{"name": "班级平均得分率", "values": rates["rates"]}],
        }

    ranking = None
    subject_rankings = []
    if is_head:
        complete = sorted(
            [s for s in matrix["students"] if s["complete"]],
            key=lambda s: (s["rank"] or 9999, s["student_no"]),
        )
        ranking = {
            "names": [s["name"] for s in complete],
            "values": [s["total"] for s in complete],
        }
    else:
        for subject in matrix["subjects"]:
            rows = []
            for student in matrix["students"]:
                item = student["scores"].get(subject["id"])
                if item and item["recorded"] and not item["absent"]:
                    rows.append((student["name"], float(item["score"]), student["student_no"]))
            rows.sort(key=lambda item: (-item[1], item[2]))
            subject_rankings.append(
                {
                    "id": f"rank-{subject['id']}",
                    "title": f"{subject['name']}排名",
                    "names": [row[0] for row in rows],
                    "values": [row[1] for row in rows],
                }
            )

    remark_distribution = None
    honors = []
    subject_compare = []
    if is_head:
        remark_distribution = class_remark_distribution(scope["class_id"], exam_id)
        honors = class_honors(scope["class_id"], exam_id)
        subject_compare = subject_rate_compare(matrix)

    trend_data = class_trend_data(scope["class_id"])
    trend = {
        "x": trend_data["x"],
        "dates": trend_data["exam_dates"],
        "series": [
            {"name": s["name"], "data": s["rates"]}
            for s in trend_data["subjects"]
            if s["id"] in visible_ids
        ],
        "y_name": "平均得分率(%)",
        "max": 100,
    }
    total_trend = None
    if is_head:
        total_trend = {
            "x": trend_data["x"],
            "dates": trend_data["exam_dates"],
            "series": [{"name": "总分平均分", "data": trend_data["total_average"]}],
            "y_name": "总分",
        }
    subject_trends = []
    if not is_head:
        for item in trend_data["subjects"]:
            if item["id"] not in visible_ids:
                continue
            subject_trends.append(
                {
                    "id": f"subtrend-{item['id']}",
                    "title": f"{item['name']}平均分趋势",
                    "x": trend_data["x"],
                    "series": [{"name": item["name"], "data": item["averages"]}],
                    "y_name": "平均分",
                }
            )

    return {
        "distributions": distributions,
        "total_distribution": _distribution_payload(total) if is_head else None,
        "radar": radar,
        "ranking": ranking,
        "subject_rankings": subject_rankings,
        "trend": trend,
        "total_trend": total_trend,
        "subject_trends": subject_trends,
        "remark_distribution": remark_distribution,
        "honors": honors,
        "subject_compare": subject_compare,
    }


@bp.route("/classes/<int:class_id>")
def class_detail(class_id):
    """班级详情分析页：班主任看本班全部科目，任课教师只看自己任教的科目。"""
    scope = _get_scope_or_403(class_id)
    class_row = get_class(class_id)
    exam, exams = _pick_exam(request.args.get("exam_id", type=int))
    # 班主任：查看本班全部七科成绩、排名、分布、趋势和雷达图。
    # allow_student_view 只控制学生端，不影响班主任/任课教师的查看权限。
    is_head = scope["is_head"]
    all_subjects = get_subjects()

    if is_head:
        visible_subjects = all_subjects
    else:
        allowed_ids = {s["id"] for s in scope["subjects"]}
        visible_subjects = [s for s in all_subjects if s["id"] in allowed_ids]

    matrix = None
    chart_payload = None
    stats = []
    total = None
    major_name = class_row.get("major") or ""
    major_grade = class_row.get("grade") or ""
    major_info = None
    major_stats = []
    major_ranking = None
    major_trend = None
    class_major_rank = None
    if exam:
        full_matrix = class_matrix(class_id, exam["id"])
        matrix = full_matrix if is_head else filter_matrix_subjects(full_matrix, [s["id"] for s in visible_subjects])
        chart_payload = _chart_payload(scope, matrix, exam["id"])
        stats = [subject_stats(matrix, s["id"]) for s in visible_subjects]
        total = total_stats(matrix) if is_head else None

        if major_name and major_name != "未设置":
            major_info = major_summary(major_name, exam["id"], major_grade)
            major_stats = [
                subject_stats(major_info["matrix"], subject["id"])
                for subject in visible_subjects
            ]
            if is_head or len(visible_subjects) == 1:
                rank_subject = None if is_head else visible_subjects[0]["id"]
                major_ranking = major_class_ranking(
                    major_name, exam["id"], rank_subject, grade=major_grade
                )
                class_major_rank = next(
                    (row["rank"] for row in major_ranking["rows"] if row["class_id"] == class_id),
                    None,
                )
            major_trend = major_trend_data(major_name, major_grade)
            if is_head:
                major_students = {s["id"]: s for s in major_info["matrix"]["students"]}
                for student in matrix["students"]:
                    major_student = major_students.get(student["id"])
                    student["major_rank"] = major_student["rank"] if major_student else None
            else:
                subject_ranks = {
                    subject["id"]: subject_rank(major_info["matrix"], subject["id"])
                    for subject in visible_subjects
                }
                for student in matrix["students"]:
                    student["major_subject_ranks"] = {
                        sid: ranks.get(student["id"]) for sid, ranks in subject_ranks.items()
                    }

    return render_template(
        "teacher/class_detail.html",
        scope=scope,
        class_row=class_row,
        exam=exam,
        exams=exams,
        is_head=is_head,
        subjects=visible_subjects,
        matrix=matrix,
        stats=stats,
        total=total,
        chart_payload=chart_payload,
        student_count=_class_student_count(class_id),
        major_name=major_name,
        major_grade=major_grade,
        major_info=major_info,
        major_stats=major_stats,
        major_ranking=major_ranking,
        major_trend=major_trend,
        class_major_rank=class_major_rank,
    )


@bp.route("/classes/<int:class_id>/permission", methods=["POST"])
def toggle_permission(class_id):
    """切换“是否允许学生在学生端查看本班成绩”的开关。"""
    class_row = get_class(class_id)
    if not class_row:
        abort(404)
    scope = teacher_scope(g.user["id"], class_id)
    if not scope or not scope["is_head"]:
        abort(403)
    new_value = 0 if class_row["allow_student_view"] else 1
    execute("UPDATE classes SET allow_student_view = %s WHERE id = %s", (new_value, class_id))
    flash("已开放班级成绩查看权限" if new_value else "已关闭班级成绩查看权限", "success")
    return redirect(url_for("teacher.class_detail", class_id=class_id, exam_id=request.form.get("exam_id")))


# --------------------------------------------------------------------------
# 成绩导入
# --------------------------------------------------------------------------
def _scope_options():
    """生成教师可选的“班级+科目”下拉选项列表。"""
    groups = []
    for scope in teacher_scopes(g.user["id"]).values():
        items = []
        if scope["is_head"]:
            items.append({"value": f"{scope['class_id']}:all", "label": "全部科目（班主任）"})
        for subject in scope["subjects"]:
            items.append(
                {
                    "value": f"{scope['class_id']}:{subject['id']}",
                    "label": subject["name"],
                }
            )
        if items:
            groups.append({"class_name": scope["class_name"], "options": items})
    return groups


def _parse_scope(raw):
    """解析页面提交上来的班级与科目选择。"""
    try:
        class_id_text, subject_id_text = (raw or "").split(":", 1)
        class_id = int(class_id_text)
        subject_id = None if subject_id_text == "all" else int(subject_id_text)
    except (ValueError, AttributeError):
        return None, None
    return class_id, subject_id


def _scope_permission(class_id, subject_id):
    """判断当前教师对指定班级的指定科目是否有操作权限。"""
    scope = teacher_scope(g.user["id"], class_id)
    if not scope:
        return None
    if subject_id is None:
        return scope if scope["is_head"] else None
    allowed = {s["id"] for s in scope["subjects"]}
    if scope["is_head"] or subject_id in allowed:
        return scope
    return None


@bp.route("/import", methods=["GET"])
def import_page():
    """成绩 Excel 导入的说明与操作入口页。"""
    return render_template(
        "teacher/import.html",
        groups=_scope_options(),
        exams=list_exams_desc(),
    )


@bp.route("/import/template")
def import_template():
    """生成并下载带填写说明的 Excel 成绩导入模板。"""
    class_id, subject_id = _parse_scope(request.args.get("scope", ""))
    if not class_id:
        abort(400, description="请选择班级和科目")
    if not _scope_permission(class_id, subject_id):
        abort(403)
    class_row = get_class(class_id)
    if not class_row:
        abort(404)
    students = class_students(class_id)
    subject = None
    if subject_id is not None:
        subject = get_subject(subject_id)
        if not subject or subject_id not in {s["id"] for s in get_subjects()}:
            abort(404)
    if subject is not None:
        label = f"{class_row['name']}_{subject['name']}"
    else:
        label = f"{class_row['name']}_全部科目"
    stream = build_template(class_row, students, subject)
    return send_file(
        stream,
        as_attachment=True,
        download_name=f"成绩导入模板_{label}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@bp.route("/import/preview", methods=["POST"])
def import_preview():
    """上传 Excel 后先做校验并预览结果，此步不写入数据库。"""
    exam_id = request.form.get("exam_id", type=int)
    scope_raw = request.form.get("scope", "")
    class_id, subject_id = _parse_scope(scope_raw)
    exam = get_exam(exam_id) if exam_id else None
    if not exam:
        flash("请选择考试", "danger")
        return redirect(url_for("teacher.import_page"))
    if not class_id or not _scope_permission(class_id, subject_id):
        flash("没有该班级/科目的成绩录入权限", "danger")
        return redirect(url_for("teacher.import_page"))

    upload = request.files.get("file")
    if not upload or not upload.filename:
        flash("请选择要上传的 Excel 文件", "danger")
        return redirect(url_for("teacher.import_page"))
    if not allowed_file(upload.filename):
        flash("只支持 .xlsx 格式的 Excel 文件", "danger")
        return redirect(url_for("teacher.import_page"))

    old = session.get("pending_import")
    if old:
        remove_file(Path(current_app.config["UPLOAD_FOLDER"]) / f"{old.get('token')}.xlsx")

    token, path, original_name = save_upload(upload, current_app.config["UPLOAD_FOLDER"])
    class_row = get_class(class_id)
    students = class_students(class_id)
    if not students:
        remove_file(path)
        flash("该班还没有学生，请先由教务添加学生", "danger")
        return redirect(url_for("teacher.import_page"))
    subject = get_subject(subject_id) if subject_id is not None else None
    if subject_id is not None and not subject:
        remove_file(path)
        flash("科目不存在", "danger")
        return redirect(url_for("teacher.import_page"))

    with path.open("rb") as handle:
        parsed = parse_workbook(handle, class_row, students, subject)

    session["pending_import"] = {
        "token": token,
        "exam_id": exam_id,
        "class_id": class_id,
        "subject_id": subject_id,
        "filename": original_name,
    }
    return render_template(
        "teacher/import_preview.html",
        exam=exam,
        class_row=class_row,
        subject=subject,
        parsed=parsed,
        token=token,
        scope=scope_raw,
        filename=original_name,
    )


@bp.route("/import/confirm", methods=["POST"])
def import_confirm():
    """预览确认无误后，把成绩正式写入数据库并记录导入日志。"""
    pending = session.get("pending_import") or {}
    token = request.form.get("token", "")
    if not pending or token != pending.get("token"):
        flash("导入会话已过期，请重新上传", "warning")
        return redirect(url_for("teacher.import_page"))

    exam_id = pending["exam_id"]
    class_id = pending["class_id"]
    subject_id = pending["subject_id"]
    exam = get_exam(exam_id)
    if not exam or not _scope_permission(class_id, subject_id):
        flash("没有导入权限或考试已不存在", "danger")
        return redirect(url_for("teacher.import_page"))

    path = Path(current_app.config["UPLOAD_FOLDER"]) / f"{token}.xlsx"
    if not path.exists():
        flash("上传文件已失效，请重新上传", "danger")
        session.pop("pending_import", None)
        return redirect(url_for("teacher.import_page"))

    class_row = get_class(class_id)
    students = class_students(class_id)
    subject = get_subject(subject_id) if subject_id is not None else None
    with path.open("rb") as handle:
        parsed = parse_workbook(handle, class_row, students, subject)

    if parsed["errors"]:
        flash("文件仍有错误，未写入数据库，请修正后重新上传", "danger")
        return redirect(url_for("teacher.import_page"))

    target_subjects = parsed["subjects"]
    rows_to_insert = []
    absent_count = 0
    for row in parsed["rows"]:
        for subject_item in target_subjects:
            item = row["scores"].get(subject_item["id"])
            if item is None:
                continue
            if item["absent"]:
                absent_count += 1
            rows_to_insert.append(
                (
                    exam_id,
                    row["student"]["id"],
                    subject_item["id"],
                    item["score"],
                    1 if item["absent"] else 0,
                    item["remark"][:100] if item["remark"] else None,
                    g.user["id"],
                )
            )

    try:
        with transaction() as cursor:
            if subject_id is None:
                cursor.execute(
                    """DELETE FROM scores WHERE exam_id = %s
                       AND student_id IN (SELECT id FROM students WHERE class_id = %s)""",
                    (exam_id, class_id),
                )
            else:
                cursor.execute(
                    """DELETE FROM scores WHERE exam_id = %s AND subject_id = %s
                       AND student_id IN (SELECT id FROM students WHERE class_id = %s)""",
                    (exam_id, subject_id, class_id),
                )
            if rows_to_insert:
                cursor.executemany(
                    """INSERT INTO scores
                       (exam_id, student_id, subject_id, score, is_absent, remark, updated_by)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    rows_to_insert,
                )
            cursor.execute(
                """INSERT INTO import_logs
                   (teacher_id, exam_id, class_id, subject_id, filename, student_count, absent_count)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (
                    g.user["id"],
                    exam_id,
                    class_id,
                    subject_id,
                    pending.get("filename", "")[:255],
                    len(parsed["rows"]),
                    absent_count,
                ),
            )
    except Exception:
        current_app.logger.exception("成绩导入失败")
        flash("导入失败，数据库已回滚，请稍后重试", "danger")
        return redirect(url_for("teacher.import_page"))

    remove_file(path)
    session.pop("pending_import", None)
    flash(
        f"导入成功：{len(parsed['rows'])} 名学生、{len(rows_to_insert)} 条成绩，缺考 {absent_count} 人次",
        "success",
    )
    return redirect(url_for("teacher.class_detail", class_id=class_id, exam_id=exam_id))


@bp.route("/import/cancel", methods=["POST"])
def import_cancel():
    """放弃本次待确认的导入，清理临时文件。"""
    pending = session.pop("pending_import", None)
    if pending:
        remove_file(Path(current_app.config["UPLOAD_FOLDER"]) / f"{pending.get('token')}.xlsx")
    flash("已取消本次导入", "info")
    return redirect(url_for("teacher.import_page"))


# --------------------------------------------------------------------------
# 单条成绩修改
# --------------------------------------------------------------------------
def _editable_subjects(scope):
    """列出当前教师可以修改成绩的科目。"""
    if scope["is_head"]:
        return get_subjects()
    return get_subjects_for_ids([s["id"] for s in scope["subjects"]])


def get_subjects_for_ids(ids):
    """按一组科目编号批量查出科目信息。"""
    allowed = set(ids)
    return [s for s in get_subjects() if s["id"] in allowed]


@bp.route("/classes/<int:class_id>/scores/<int:student_id>", methods=["GET", "POST"])
def score_edit(class_id, student_id):
    """查看并修改某个学生某班的单科成绩（GET 显示表单，POST 保存）。"""
    scope = _get_scope_or_403(class_id)
    student = get_student(student_id)
    if not student or student["class_id"] != class_id:
        abort(404)
    exam, exams = _pick_exam(request.values.get("exam_id", type=int))
    if not exam:
        flash("还没有考试，无法录入成绩", "warning")
        return redirect(url_for("teacher.class_detail", class_id=class_id))

    edit_subjects = _editable_subjects(scope)
    if not edit_subjects:
        abort(403, description="你在该班没有任教学科，不能修改成绩。")

    matrix = None
    entries = []
    if request.method == "POST":
        errors = []
        submitted = []
        for subject in edit_subjects:
            sid = subject["id"]
            absent = bool(request.form.get(f"absent_{sid}"))
            raw = request.form.get(f"score_{sid}", "").strip()
            remark = request.form.get(f"remark_{sid}", "").strip()[:100]
            base_version_raw = request.form.get(f"version_{sid}", "").strip()
            try:
                base_version = int(base_version_raw) if base_version_raw else 0
            except ValueError:
                base_version = 0
            full = float(subject["full_score"])
            score = None
            if absent:
                remark = remark or "缺考"
            else:
                if not raw:
                    errors.append(f"{subject['name']}：请填写成绩，或勾选缺考")
                    score = None
                else:
                    try:
                        score = Decimal(raw).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
                    except (InvalidOperation, ValueError):
                        errors.append(f"{subject['name']}：成绩必须是数字")
                        score = None
                    else:
                        if score < 0 or score > Decimal(str(full)):
                            errors.append(f"{subject['name']}：成绩必须在 0~{full:g} 之间")
            submitted.append(
                {
                    "subject": subject,
                    "score": raw,
                    "absent": absent,
                    "remark": remark,
                    "version": base_version,
                    "error": None,
                }
            )
        if errors:
            for error in errors:
                flash(error, "danger")
            entries = submitted
        else:
            conflicts = []
            saved = 0
            try:
                with transaction() as cursor:
                    for item in submitted:
                        sid = item["subject"]["id"]
                        name = item["subject"]["name"]
                        base_version = item.get("version", 0)
                        new_score = (
                            None
                            if item["absent"]
                            else float(Decimal(item["score"]).quantize(Decimal("0.1")))
                        )
                        new_absent = 1 if item["absent"] else 0
                        new_remark = item["remark"] or None

                        # 第一步：带着“我打开页面时看到的版本号”去做条件更新（CAS）。
                        # 版本号对得上才写，对不上说明这一格在我提交前已经被别人改过了。
                        cursor.execute(
                            """UPDATE scores
                               SET score = %s, is_absent = %s, remark = %s,
                                   updated_by = %s, version = version + 1
                               WHERE exam_id = %s AND student_id = %s
                                 AND subject_id = %s AND version = %s""",
                            (
                                new_score,
                                new_absent,
                                new_remark,
                                g.user["id"],
                                exam["id"],
                                student_id,
                                sid,
                                base_version,
                            ),
                        )
                        if cursor.rowcount == 1:
                            saved += 1
                            continue

                        # 第二步：更新 0 行，分两种情况——本来就没这条记录 / 被别人抢先改了
                        cursor.execute(
                            """SELECT s.score, s.is_absent, s.remark, s.version,
                                      u.real_name AS editor
                               FROM scores s
                               LEFT JOIN users u ON u.id = s.updated_by
                               WHERE s.exam_id = %s AND s.student_id = %s AND s.subject_id = %s""",
                            (exam["id"], student_id, sid),
                        )
                        current = cursor.fetchone()
                        if current is None:
                            if base_version != 0:
                                conflicts.append(f"{name}：这条成绩已被他人删除，本次未保存")
                                continue
                            cursor.execute(
                                """INSERT INTO scores
                                   (exam_id, student_id, subject_id, score, is_absent, remark, updated_by, version)
                                   VALUES (%s, %s, %s, %s, %s, %s, %s, 1)""",
                                (
                                    exam["id"],
                                    student_id,
                                    sid,
                                    new_score,
                                    new_absent,
                                    new_remark,
                                    g.user["id"],
                                ),
                            )
                            saved += 1
                            continue

                        if current["is_absent"]:
                            shown = "缺考"
                        elif current["score"] is None:
                            shown = "空"
                        else:
                            shown = f"{float(current['score']):.1f} 分"
                        editor = current["editor"] or "其他教师"
                        conflicts.append(
                            f"{name}：该成绩在你提交前已被{editor}修改（现值 {shown}），本次未保存，请刷新页面确认后再改"
                        )
            except Exception:
                current_app.logger.exception("保存成绩失败")
                flash("保存失败，请稍后重试", "danger")
            else:
                if saved:
                    flash(f"已保存 {student['real_name']} 的{exam['name']}成绩（{saved} 科）", "success")
                    _try_auto_sync()
                for message in conflicts:
                    flash(message, "warning")
                return redirect(
                    url_for(
                        "teacher.student_detail",
                        class_id=class_id,
                        student_id=student_id,
                        exam_id=exam["id"],
                    )
                )
    else:
        matrix = class_matrix(class_id, exam["id"])
        row = next((s for s in matrix["students"] if s["id"] == student_id), None)
        if row is None:
            abort(404)
        # 取每科的当前版本号，随表单一起提交回去，用于保存时的乐观锁校验
        versions = {
            r["subject_id"]: r["version"]
            for r in query_all(
                "SELECT subject_id, version FROM scores WHERE exam_id = %s AND student_id = %s",
                (exam["id"], student_id),
            )
        }
        for subject in edit_subjects:
            item = row["scores"][subject["id"]]
            entries.append(
                {
                    "subject": subject,
                    "score": "" if item["score"] is None else f"{item['score']:.1f}",
                    "absent": item["absent"],
                    "remark": item["remark"],
                    "version": versions.get(subject["id"], 0),
                    "error": None,
                }
            )

    return render_template(
        "teacher/score_edit.html",
        class_row=get_class(class_id),
        student=student,
        exam=exam,
        exams=exams,
        entries=entries,
    )


# --------------------------------------------------------------------------
# 学生个人分析
# --------------------------------------------------------------------------
@bp.route("/classes/<int:class_id>/students/<int:student_id>")
def student_detail(class_id, student_id):
    """查看某个学生在本班的个人成绩详情页。"""
    scope = _get_scope_or_403(class_id)
    class_row = get_class(class_id)
    student = get_student(student_id)
    if not student or student["class_id"] != class_id:
        abort(404)
    exam, exams = _pick_exam(request.args.get("exam_id", type=int))
    is_head = scope["is_head"]
    visible_subjects = _editable_subjects(scope)
    visible_ids = {s["id"] for s in visible_subjects}
    major = class_row.get("major") or student.get("major") or ""
    major_grade = class_row.get("grade") or student.get("grade") or ""
    baseline = request.args.get("baseline") == "major"

    data = None
    major_data = None
    major_rank = None
    if exam:
        full_data = student_exam_data(student_id, exam["id"], class_id)
        if full_data is None:
            abort(404)
        if is_head:
            data = full_data
        else:
            filtered_matrix = filter_matrix_subjects(full_data["matrix"], visible_ids)
            student_row = next(
                (s for s in filtered_matrix["students"] if s["id"] == student_id), None
            )
            data = {
                "matrix": filtered_matrix,
                "student": student_row,
                "stats": {sid: stat for sid, stat in full_data["stats"].items() if sid in visible_ids},
                "total": None,
                "class_rates": full_data["class_rates"],
            }
        if major and major != "未设置":
            major_full = student_major_data(student_id, exam["id"], major, major_grade)
            if major_full:
                if is_head:
                    major_data = major_full
                    major_rank = major_full["student"]["rank"]
                else:
                    major_matrix_data = filter_matrix_subjects(major_full["matrix"], visible_ids)
                    major_student = next(
                        (s for s in major_matrix_data["students"] if s["id"] == student_id),
                        None,
                    )
                    major_data = {
                        "matrix": major_matrix_data,
                        "student": major_student,
                        "stats": {
                            sid: stat
                            for sid, stat in major_full["stats"].items()
                            if sid in visible_ids
                        },
                        "total": None,
                    }
                    if len(visible_subjects) == 1:
                        major_rank = subject_rank(
                            major_matrix_data, visible_subjects[0]["id"]
                        ).get(student_id)
    if baseline and not major_data:
        baseline = False

    active_stats = major_data["stats"] if baseline else (data["stats"] if data else {})
    active_total = major_data["total"] if baseline else (data["total"] if data else None)
    baseline_label = "本年级专业平均" if baseline else "班级平均"
    rank_label = "本年级专业排名" if is_head else "本年级专业单科排名"

    history = []
    for item in student_history(student_id, class_id, major=major or None, grade=major_grade):
        item = dict(item)
        if not is_head:
            item["student"] = dict(item["student"])
            item["student"]["scores"] = {
                sid: value for sid, value in item["student"]["scores"].items() if sid in visible_ids
            }
        history.append(item)

    chart_payload = None
    if data:
        own_rates = []
        compare_rates = []
        indicators = []
        for subject in visible_subjects:
            stat = active_stats.get(subject["id"]) or subject_stats(data["matrix"], subject["id"])
            indicators.append(subject["name"])
            item = data["student"]["scores"].get(subject["id"]) if data["student"] else None
            if item and item["recorded"] and not item["absent"]:
                own_rates.append(round(float(item["score"]) / float(subject["full_score"]) * 100, 1))
            else:
                own_rates.append(0)
            compare_rates.append(round((stat["average"] or 0) / float(subject["full_score"]) * 100, 1))
        trend_data = student_trend_data(student_id, class_id, major=major or None, grade=major_grade)
        trend_subjects = [s for s in trend_data["subjects"] if s["id"] in visible_ids]
        if baseline:
            for subject in trend_subjects:
                subject["average"] = subject.get("major_average") or []
            if trend_data["total"]:
                trend_data["total"]["average"] = trend_data["total"].get("major_average") or []
        chart_payload = {
            "radar": {
                "indicators": indicators,
                "series": [
                    {"name": student["real_name"], "values": own_rates},
                    {"name": baseline_label, "values": compare_rates},
                ],
            },
            "trend": {
                "x": trend_data["x"],
                "dates": trend_data["exam_dates"],
                "subjects": trend_subjects,
                "total": trend_data["total"] if is_head else None,
            },
            "is_head": is_head,
            "baseline": "major" if baseline else "class",
        }

    # 该生这场考试的学情评语（可能为空：班主任还没点过“AI 生成评语”）
    # 关注 review_status：待审批的草稿只在教师端可见，学生端看不到
    remark = None
    if exam:
        remark = query_one(
            "SELECT tag, comment, review_status, reviewed_at FROM student_remarks"
            " WHERE student_id = %s AND exam_id = %s",
            (student_id, exam["id"]),
        )

    return render_template(
        "teacher/student_detail.html",
        scope=scope,
        class_row=class_row,
        student=student,
        exam=exam,
        exams=exams,
        data=data,
        history=history,
        subjects=visible_subjects,
        is_head=is_head,
        chart_payload=chart_payload,
        stats=active_stats,
        total=active_total,
        baseline="major" if baseline else "class",
        baseline_label=baseline_label,
        major_name=major,
        major_grade=major_grade,
        major_data=major_data,
        major_rank=major_rank,
        rank_label=rank_label,
        remark=remark,
    )


# --------------------------------------------------------------------------
# AI 学情评语：生成 -> 写 student_remarks -> 学生详情页展示 -> 班级环形图联动
# --------------------------------------------------------------------------
@bp.post("/classes/<int:class_id>/students/<int:student_id>/comment")
def generate_student_comment(class_id, student_id):
    """班主任点“AI 生成评语”：算标签、出评语、落库（同生同考覆盖）。"""
    # 1. 权限：必须是这个班的班主任（任课教师 403）
    scope = _get_scope_or_403(class_id)
    if not scope["is_head"]:
        abort(403, description="只有班主任可以填写学情评语。")

    # 2. 选定考试：_pick_exam 只收一个参数，且返回 (exam, exams) 二元组
    exam, _exams = _pick_exam(request.values.get("exam_id", type=int))
    back = dict(class_id=class_id, student_id=student_id)
    if not exam:
        flash("暂无考试，无法生成评语。", "warning")
        return redirect(url_for("teacher.student_detail", **back))

    exam_id = exam["id"]
    back["exam_id"] = exam_id
    if request.values.get("baseline") == "major":
        back["baseline"] = "major"

    # 3. 取数：student_exam_data 必须带 class_id；student_history 也必须带
    class_row = get_class(class_id)
    data = student_exam_data(student_id, exam_id, class_id)
    if not data:
        flash("该生这场考试暂无成绩，无法生成评语。", "warning")
        return redirect(url_for("teacher.student_detail", **back))

    history = student_history(
        student_id,
        class_id,
        major=(class_row or {}).get("major") or None,
        grade=(class_row or {}).get("grade"),
    )

    # 4. 生成摘要 -> 评语 -> 标签
    #    顺手取“上一条评语”，让模型避免重复表述（提示词里的 {last_comment}）
    last_row = query_one(
        "SELECT r.comment FROM student_remarks r JOIN exams e ON e.id = r.exam_id"
        " WHERE r.student_id = %s AND r.exam_id <> %s"
        " ORDER BY e.exam_date DESC, e.id DESC LIMIT 1",
        (student_id, exam_id),
    )
    summary = build_summary(
        data,
        history,
        exam_name=exam.get("name", ""),
        context={"last_comment": (last_row or {}).get("comment")},
    )
    text, source = generate_comment(summary)
    tag = pick_tag(summary)

    # 5. 落库：(student_id, exam_id) 唯一，重复点就是覆盖，环形图不会重复计数
    #    每次生成都回到「待审批」，必须班主任点“通过并发布”学生才看得到
    execute(
        "INSERT INTO student_remarks (student_id, exam_id, teacher_id, tag, comment, review_status)"
        " VALUES (%s, %s, %s, %s, %s, '待审批')"
        " ON DUPLICATE KEY UPDATE teacher_id = VALUES(teacher_id),"
        " tag = VALUES(tag), comment = VALUES(comment),"
        " review_status = '待审批', reviewed_by = NULL, reviewed_at = NULL",
        (student_id, exam_id, g.user["id"], tag, text[:255]),
    )

    label = "在线模型" if source == "llm" else "规则引擎"
    reason = summary.get("sanity_reason")
    if reason:
        flash("在线模型的输出与成绩数据对不上（%s），已自动改用本地规则引擎生成。"
              "评语草稿已生成（标签：%s），请核对后点「通过并发布」学生才可见。"
              % (reason, tag), "warning")
    else:
        flash("评语草稿已生成（来源：%s，标签：%s），请核对无误后点「通过并发布」学生才可见。"
              % (label, tag), "warning")
    _try_auto_sync()
    return redirect(url_for("teacher.student_detail", **back))


@bp.post("/classes/<int:class_id>/students/<int:student_id>/comment/approve")
def approve_student_comment(class_id, student_id):
    """班主任审批：把草稿标记为“已通过”，学生端和环形图才开始统计。"""
    scope = _get_scope_or_403(class_id)
    if not scope["is_head"]:
        abort(403, description="只有班主任可以审批学情评语。")

    exam, _exams = _pick_exam(request.values.get("exam_id", type=int))
    back = dict(class_id=class_id, student_id=student_id)
    if not exam:
        flash("暂无考试，无法审批。", "warning")
        return redirect(url_for("teacher.student_detail", **back))
    back["exam_id"] = exam["id"]
    if request.values.get("baseline") == "major":
        back["baseline"] = "major"

    row = query_one(
        "SELECT id, review_status FROM student_remarks WHERE student_id = %s AND exam_id = %s",
        (student_id, exam["id"]),
    )
    if not row:
        flash("没有可审批的评语草稿。", "warning")
        return redirect(url_for("teacher.student_detail", **back))
    if row["review_status"] == "已通过":
        flash("这条评语已经是已通过状态，无需重复审批。", "info")
        return redirect(url_for("teacher.student_detail", **back))

    execute(
        "UPDATE student_remarks SET review_status = '已通过', reviewed_by = %s, reviewed_at = NOW()"
        " WHERE student_id = %s AND exam_id = %s",
        (g.user["id"], student_id, exam["id"]),
    )
    flash("已通过审批，学生端现在可以看到这条评语。", "success")
    return redirect(url_for("teacher.student_detail", **back))


@bp.post("/classes/<int:class_id>/students/<int:student_id>/comment/revoke")
def revoke_student_comment(class_id, student_id):
    """班主任作废：删掉这条评语（草稿不满意就作废重写，学生端永远看不到）。"""
    scope = _get_scope_or_403(class_id)
    if not scope["is_head"]:
        abort(403, description="只有班主任可以作废学情评语。")

    exam, _exams = _pick_exam(request.values.get("exam_id", type=int))
    back = dict(class_id=class_id, student_id=student_id)
    if not exam:
        flash("暂无考试，无法作废。", "warning")
        return redirect(url_for("teacher.student_detail", **back))
    back["exam_id"] = exam["id"]
    if request.values.get("baseline") == "major":
        back["baseline"] = "major"

    execute(
        "DELETE FROM student_remarks WHERE student_id = %s AND exam_id = %s",
        (student_id, exam["id"]),
    )
    flash("已作废这条评语，可重新生成。", "info")
    return redirect(url_for("teacher.student_detail", **back))


# --------------------------------------------------------------------------
# 数据同步：导出/导入数据包（手动回传） + 局域网自动同步的配置页
#   合并规则见 sync_merge.py；这里只负责页面与文件下发，避免两套逻辑走偏。
# --------------------------------------------------------------------------

def _lan_address():
    """猜出本机在局域网里的 IPv4 地址，显示给用户抄到手机的「连接电脑」里。

    做法：开一个 UDP socket 假装往公网发一个包（不会真的发出去），
    操作系统会选好一张网卡，这时就能读到本机在那张网卡上的地址。
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(1)
        sock.connect(("8.8.8.8", 80))
        addr = sock.getsockname()[0]
        sock.close()
        return addr
    except Exception:               # noqa: BLE001
        return "127.0.0.1"


@bp.route("/sync")
def sync_page():
    """数据同步页：手动导出/导入数据包 + 局域网自动同步的连接信息。"""
    port = current_app.config.get("SYNC_PORT") or 5000
    return render_template(
        "teacher/sync.html",
        result=None,
        lan_host=_lan_address(),
        lan_port=port,
        sync_token=current_app.config.get("SYNC_TOKEN") or "",
        is_mobile=bool(current_app.config.get("LUOPAN_MOBILE")),
        peer=request.args.get("peer", ""),
    )


@bp.route("/export-sync")
def export_sync():
    """把本机成绩和评语打成 JSON 数据包（手机端用它把改动带回电脑）。"""
    payload = build_package(
        query_all,
        source="mobile" if current_app.config.get("LUOPAN_MOBILE") else "desktop",
    )
    body = json.dumps(payload, ensure_ascii=False, indent=1)
    stamp = datetime.now().strftime("%m%d-%H%M")
    return current_app.response_class(
        body,
        mimetype="application/json",
        headers={"Content-Disposition": f'attachment; filename="luopan-sync-{stamp}.json"'},
    )


@bp.route("/import-sync", methods=["POST"])
def import_sync():
    """上传另一端（手机/电脑）导出的数据包，按版本号合并进本机数据库。"""
    upload = request.files.get("package")
    if not upload or not upload.filename:
        flash("请先选择数据包文件（luopan-sync-xxxx.json）", "danger")
        return redirect(url_for("teacher.sync_page"))
    try:
        payload = json.loads(upload.read().decode("utf-8"))
        result = merge_package(payload, g.user["id"], query_all, transaction)
    except Exception:                # noqa: BLE001
        current_app.logger.exception("导入数据包失败")
        flash("数据包读不出来或导入失败，本机数据没有被改动。", "danger")
        return redirect(url_for("teacher.sync_page"))

    if result["total_new"] or result["total_updated"]:
        flash(
            f"导入完成：新增 {result['total_new']} 条、覆盖 {result['total_updated']} 条、"
            f"跳过 {result['total_skip']} 条（本机更新或内容相同）。", "success"
        )
    else:
        flash(f"没有需要导入的改动：{result['total_skip']} 条与本机一致或本机更新。", "info")
    if result["total_conflict"]:
        flash(f"有 {result['total_conflict']} 条冲突未导入，请看下方清单人工确认。", "warning")

    port = current_app.config.get("SYNC_PORT") or 5000
    return render_template(
        "teacher/sync.html",
        result=result,
        lan_host=_lan_address(),
        lan_port=port,
        sync_token=current_app.config.get("SYNC_TOKEN") or "",
        is_mobile=bool(current_app.config.get("LUOPAN_MOBILE")),
        peer="",
    )


# --------------------------------------------------------------------------
# 手机端专用：连接电脑（局域网自动同步）
# --------------------------------------------------------------------------
@bp.route("/peer", methods=["GET", "POST"])
def peer_settings():
    """手机端「连接电脑」：填电脑 IP / 端口 / 同步口令，保存后可以一键同步。"""
    if not current_app.config.get("LUOPAN_MOBILE"):
        flash("「连接电脑」只在手机端使用；电脑端请用上面的数据包方式。", "info")
        return redirect(url_for("teacher.sync_page"))

    from sync_client import get_last_result, get_peer, save_peer   # 只在手机端导入

    if request.method == "POST":
        host = request.form.get("host", "").strip()
        port = request.form.get("port", "5000").strip()
        token = request.form.get("token", "").strip()
        if not host or not port.isdigit():
            flash("请填写电脑的 IP 和端口（端口一般是 5000）", "danger")
        else:
            save_peer(host, int(port), token)
            flash(f"已保存电脑地址 {host}:{port}，之后每次改成绩会自动同步一次。", "success")
            return redirect(url_for("teacher.peer_settings"))

    return render_template(
        "teacher/peer.html",
        peer=get_peer(),
        last=get_last_result(),
    )


@bp.route("/peer/sync", methods=["POST"])
def peer_sync_now():
    """手机端点「立即同步」：先拉电脑的包合并到本地，再把自己的改动推给电脑。"""
    from sync_client import sync_now

    result = sync_now(manual=True)
    if result.get("ok"):
        flash(result.get("message", "同步完成"), "success")
    else:
        flash(result.get("message", "同步失败"), "danger")
    return redirect(url_for("teacher.peer_settings"))

#====================================================================
# 文件 30：luopan\comment_ai.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\comment_ai.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# AI 学情评语引擎：把一次考试的成绩数据整理成“摘要”，
# 再据此生成一段中文评语，并给出学情标签（拔尖/稳步/中等/待提升/预警）。
#
# 两个出口：
#   generate_comment(summary) -> (评语正文, 来源, 错误信息)
#   来源为 "llm"（在线模型）或 "rule"（本地规则引擎）。
#   在线模型不可用/超时/未开开关时，自动降级到规则引擎，保证永远有评语。
#
# 说明：本文件与 app.py、services.py、db.py 同级，都在 app 目录下，
# 因此 blueprints/teacher.py 里可以直接 from comment_ai import ...
# ============================================================

"""AI 学情评语：摘要构建、规则引擎、可选在线模型。"""
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

# 学情标签五档的唯一来源：services.py 里定义，与 schema.sql 的 ENUM 完全一致
from services import REMARK_TAGS


def _as_float(value):
    """数据库里分数是 DECIMAL，转成 float 才能被 json 序列化（在线模型必须）。"""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def build_summary(data, history, exam_name="", context=None):
    """把 student_exam_data 的返回值压成给模型/规则引擎看的摘要。

    data 结构：{matrix, student, stats, total, class_rates}
      - stats 是 dict：科目 id -> 该科统计（含 subject 子字典、average 等）
      - student.scores 是 dict：科目 id -> {score, absent, recorded, remark}
      - data["total"] 是总分统计：class_size / average / full_score / count
    history 来自 student_history，每项含 student.total（历史总分）。
    context 可选：{"last_comment": 上一条评语, "major_rank": 专业排名}。
    """
    stats = data.get("stats") or {}
    stu_scores = (data.get("student") or {}).get("scores") or {}
    total = _as_float((data.get("student") or {}).get("total"))

    subjects = []
    for sid, stat in stats.items():
        item = stu_scores.get(sid) or stu_scores.get(str(sid)) or {}
        score = _as_float(item.get("score"))
        subject_row = stat.get("subject") or {}

        if item.get("absent"):
            status = "absent"          # 个人缺考（有记录但标记缺考）
        elif item.get("recorded") is False or score is None:
            status = "missing"         # 未录入
        else:
            status = "ok"

        absent_count = stat.get("absent")
        subjects.append({
            "id": sid,
            "name": subject_row.get("name") or "科目%d" % sid,
            "score": score,
            "class_avg": _as_float(stat.get("average")),   # 班级平均（缺考不计入）
            "absent_count": int(absent_count) if absent_count is not None else None,
            "full_score": _as_float(subject_row.get("full_score")) or _as_float(stat.get("full_score")) or 100.0,
            "status": status,
        })

    trend = []
    for row in (history or [])[-3:]:
        value = (row.get("student") or {}).get("total")
        if isinstance(value, (int, float)):
            trend.append(float(value))

    student = data.get("student") or {}
    totals = data.get("total") or {}
    context = context or {}

    return {
        "exam": exam_name,
        "total": total,
        "complete": bool(student.get("complete")),
        "rank": student.get("rank"),
        "class_size": totals.get("class_size"),
        "class_avg_total": _as_float(totals.get("average")),
        "full_score_total": _as_float(totals.get("full_score")),
        "major_rank": context.get("major_rank"),
        "last_comment": context.get("last_comment"),
        "subjects": subjects,
        "trend": trend,
    }


def subject_text(subjects):
    """把各科压成一行一句，方便模型引用，也方便人眼核对。"""
    lines = []
    for subject in subjects or []:
        name = subject.get("name")
        if subject.get("status") == "absent":
            lines.append("%s 缺考" % name)
            continue
        if subject.get("status") == "missing":
            lines.append("%s 未录入" % name)
            continue
        score = subject.get("score")
        full = subject.get("full_score") or 100
        avg = subject.get("class_avg")
        if avg is None:
            lines.append("%s %s/%s（无班级平均）" % (name, _fmt_num(score), _fmt_num(full)))
        else:
            gap = float(score) - float(avg)
            lines.append("%s %s/%s（班均 %s，%s班均 %s）" % (
                name, _fmt_num(score), _fmt_num(full), _fmt_num(avg),
                "高于" if gap >= 0 else "低于", _fmt_num(abs(gap)),
            ))
    return "；".join(lines)


def _fmt_num(value):
    """分数显示：整数就不带小数点，否则保留一位。"""
    if value is None:
        return "—"
    number = float(value)
    return ("%d" % number) if abs(number - round(number)) < 1e-6 else ("%.1f" % number)


def prompt_mapping(summary):
    """把摘要转成提示词占位符的取值表。"""
    subjects = summary.get("subjects") or []
    absent = [s["name"] for s in subjects if s.get("status") == "absent"]
    missing = [s["name"] for s in subjects if s.get("status") == "missing"]
    rank = summary.get("rank")
    if rank is None:
        rank_text = "未参与（七科未齐）"
    else:
        rank_text = "第 %s 名" % rank

    total = summary.get("total")
    if total is None:
        total_text = "无"
    elif summary.get("complete"):
        total_text = _fmt_num(total)
    else:
        total_text = "%s（七科未齐，非完整总分）" % _fmt_num(total)

    trend = summary.get("trend") or []
    return {
        "exam": summary.get("exam") or "未指定考试",
        "total": total_text,
        "complete": "七科齐全" if summary.get("complete") else "成绩不完整",
        "rank": rank_text,
        "major_rank": summary.get("major_rank") or "无",
        "class_size": summary.get("class_size") or "—",
        "class_avg_total": _fmt_num(summary.get("class_avg_total")),
        "full_score_total": _fmt_num(summary.get("full_score_total")),
        "tag": summary.get("tag") or "无",
        "subjects": subject_text(subjects) or "无",
        "absent": "、".join(absent) if absent else "无",
        "missing": "、".join(missing) if missing else "无",
        "trend": " → ".join(_fmt_num(v) for v in trend) if trend else "无",
        "last_comment": summary.get("last_comment") or "无",
        "status": "；".join("%s %s" % (s["name"], s["status"]) for s in subjects),
    }


def pick_tag(summary):
    """按“得分率差”判学情标签，避免 100/130/120 跨科目混算原始分。

    用每科 (我的分数 - 班级平均) / 该科满分 求差，再取各科平均：
      >= +10% 拔尖 / >= +3% 稳步 / 上下 3% 内 中等 / >= -10% 待提升 / 其余 预警
    没有任何可比科目时返回第 3 档（中等）。
    """
    diffs = []
    for subject in summary.get("subjects") or []:
        if subject.get("status") != "ok":
            continue
        score = subject.get("score")
        avg = subject.get("class_avg")
        full = subject.get("full_score") or 100
        if isinstance(score, (int, float)) and isinstance(avg, (int, float)) and full:
            diffs.append((float(score) - float(avg)) / float(full))

    if not diffs:
        # 没有可比科目：若存在缺考/未录入，说明数据不完整，落到“待提升”提醒关注
        has_gap = any(s.get("status") in ("absent", "missing")
                      for s in summary.get("subjects") or [])
        return REMARK_TAGS[3] if has_gap else REMARK_TAGS[2]

    diff = sum(diffs) / len(diffs)
    if diff >= 0.10:
        return REMARK_TAGS[0]
    if diff >= 0.03:
        return REMARK_TAGS[1]
    if diff >= -0.03:
        return REMARK_TAGS[2]
    if diff >= -0.10:
        return REMARK_TAGS[3]
    return REMARK_TAGS[4]


def rule_comment(summary):
    """本地规则引擎：不联网也能写出结构完整的评语。"""
    parts = []
    ok = [s for s in summary.get("subjects") or []
          if s.get("status") == "ok" and isinstance(s.get("score"), (int, float))]

    if ok:
        best = max(ok, key=lambda x: x["score"])
        weak = min(ok, key=lambda x: x["score"])
        parts.append("本次%s表现较好" % best["name"])

        avg = weak.get("class_avg")
        if isinstance(avg, (int, float)):
            if weak["score"] < avg:
                parts.append("%s低于班级平均，建议加强巩固" % weak["name"])
            else:
                parts.append("%s达到班级平均，继续保持" % weak["name"])

    absent = [s["name"] for s in summary.get("subjects") or [] if s.get("status") == "absent"]
    missing = [s["name"] for s in summary.get("subjects") or [] if s.get("status") == "missing"]
    if absent:
        parts.append("%s缺考，请及时补测" % "、".join(absent))
    if missing:
        parts.append("%s尚未录入，请核对" % "、".join(missing))

    trend = summary.get("trend") or []
    # 一科有效成绩都没有时（全缺考/全未录入），谈总分趋势没有意义，直接跳过
    if ok and len(trend) >= 2:
        if trend[-1] > trend[-2]:
            parts.append("总分较上次有提升")
        elif trend[-1] < trend[-2]:
            parts.append("总分较上次有波动，建议复盘错题")
        else:
            parts.append("总分与上次基本持平")

    if not parts:
        parts.append("本次数据不足，建议结合课堂表现综合观察")
    return ("；".join(parts))[:150] + "。"


# ============================================================
# AI 接入配置
# 存在 app/ai_config.json：跟着项目文件夹走，拷到 U 盘换个盘符也能用；
# 优先于 .env，因为 .env 只在进程启动时读一次，登录页保存后必须立即生效。
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
try:                                   # 与 config.py 保持同一套可写目录规则
    from config import DATA_DIR as _DATA_DIR
    _WRITE_DIR = Path(_DATA_DIR)
except Exception:                      # 极端情况下退回本文件所在目录
    _WRITE_DIR = BASE_DIR
AI_CONFIG_PATH = _WRITE_DIR / "ai_config.json"
AI_PROMPT_PATH = _WRITE_DIR / "ai_prompt.txt"      # 提示词外置，改完立即生效，不用重启
_PROMPT_TEMPLATE_PATH = BASE_DIR / "ai_prompt.txt"  # APK 里只读目录中的默认模板

DEFAULT_PROMPT = """[system]
你是中职学校班主任助手，只根据给定数据写学情评语。
硬性约束：
1. 只能引用下面出现的事实，不推算、不杜撰任何数字；缺考、未录入就照实写。
2. 60 到 80 个汉字，一到两句；不用 Markdown、不用引号、不加“评语：”之类前缀。
3. 结构：先肯定一科表现，再指出最需要改进的一科（与班级平均对比），
   最后给一条具体可执行的学习建议。
4. 不评价性格、家庭、外貌；不使用行政处罚式措辞。

[user]
考试：{exam}
总分：{total}｜班级人数 {class_size}｜班级平均 {class_avg_total}｜班级排名 {rank}
学情判档：{tag}
各科：{subjects}
缺考：{absent}
未录入：{missing}
最近三次总分：{trend}
上一条评语（避免重复表述）：{last_comment}
"""

# 常见服务商预设：登录页选服务商就自动带出地址和模型，不用手填
PROVIDERS = {
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com/chat/completions",
        "model": "deepseek-chat",
    },
    "ark": {
        "label": "火山方舟（豆包）",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
        "model": "",
    },
    "custom": {
        "label": "自定义（OpenAI 兼容）",
        "base_url": "",
        "model": "",
    },
}

DEFAULT_BASE_URL = PROVIDERS["deepseek"]["base_url"]
DEFAULT_MODEL = PROVIDERS["deepseek"]["model"]

PLACEHOLDER_RE = re.compile(r"\{([a-z_]+)\}")


def load_prompt():
    """读 ai_prompt.txt；文件不存在就自动生成一份默认提示词。

    每次调用都重新读文件，所以改完提示词立即生效，不需要重启网站。
    Android 版里提示词在只读的代码目录，第一次运行会复制到可写目录，
    之后改可写目录那份就生效（代码目录那份作为出厂模板）。
    """
    try:
        text = AI_PROMPT_PATH.read_text(encoding="utf-8")
        if text.strip():
            return text
    except (OSError, UnicodeError):
        pass
    template = DEFAULT_PROMPT
    try:
        if _PROMPT_TEMPLATE_PATH != AI_PROMPT_PATH and _PROMPT_TEMPLATE_PATH.exists():
            template = _PROMPT_TEMPLATE_PATH.read_text(encoding="utf-8") or DEFAULT_PROMPT
    except (OSError, UnicodeError):
        template = DEFAULT_PROMPT
    try:
        AI_PROMPT_PATH.parent.mkdir(parents=True, exist_ok=True)
        AI_PROMPT_PATH.write_text(template, encoding="utf-8")
    except OSError:
        pass
    return template


def split_prompt(text):
    """把提示词文件拆成 (system 段, user 段)；没写标记就整份当 user。"""
    system_parts, user_parts, current = [], [], None
    for line in (text or "").splitlines():
        stripped = line.strip()
        if stripped == "[system]":
            current = "system"
            continue
        if stripped == "[user]":
            current = "user"
            continue
        if current == "system":
            system_parts.append(line)
        elif current == "user":
            user_parts.append(line)
    if not system_parts and not user_parts:
        return "", (text or "").strip()
    return "\n".join(system_parts).strip(), "\n".join(user_parts).strip()


def fill_prompt(template, mapping):
    """把 {键} 换成真实内容；未知占位符原样留着，空值显示“无”。"""

    def replace(match):
        key = match.group(1)
        if key not in mapping:
            return match.group(0)
        value = mapping[key]
        if value is None or value == "" or value == []:
            return "无"
        return str(value)

    return PLACEHOLDER_RE.sub(replace, template)


def load_ai_config():
    """读 app/ai_config.json。文件不存在或内容坏了都返回空字典，不抛异常。"""
    try:
        with AI_CONFIG_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_ai_config(config):
    """原子写：先写临时文件再替换，避免 U 盘写一半断电把配置写坏。"""
    payload = dict(config or {})
    temp_path = AI_CONFIG_PATH.with_name(AI_CONFIG_PATH.name + ".tmp")
    with temp_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp_path, AI_CONFIG_PATH)
    return payload


def clear_ai_config():
    """删除配置文件（登录页“清除已保存的 Key”）。"""
    for path in (AI_CONFIG_PATH, AI_CONFIG_PATH.with_name(AI_CONFIG_PATH.name + ".tmp")):
        try:
            path.unlink()
        except FileNotFoundError:
            continue
        except OSError:
            continue


def mask_key(key):
    """只露头尾，日志和页面都不出现完整 Key。"""
    if not key:
        return ""
    if len(key) <= 10:
        return key[:2] + "****"
    return "%s****%s" % (key[:6], key[-4:])


def describe_ai_config():
    """给登录页看的“当前状态”，绝不返回完整 Key。"""
    config = load_ai_config()
    file_key = (config.get("api_key") or "").strip()
    env_key = (os.environ.get("LLM_API_KEY") or "").strip()

    if file_key:
        source = "配置文件"
        key = file_key
    elif env_key:
        source = "环境变量"
        key = env_key
    else:
        return {
            "configured": False,
            "source": "",
            "provider": "",
            "base_url": "",
            "model": "",
            "enabled": False,
            "masked": "",
        }

    provider = config.get("provider") or ("deepseek" if not env_key else "环境变量")
    return {
        "configured": True,
        "source": source,
        "provider": provider,
        "base_url": config.get("base_url") or os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL),
        "model": config.get("model") or os.environ.get("LLM_MODEL", DEFAULT_MODEL),
        "enabled": bool(config.get("enabled", True)) if file_key else os.environ.get("LLM_ENABLED") == "1",
        "masked": mask_key(key),
    }


def resolve_llm_settings():
    """真正调用前取参数：配置文件优先，其次环境变量，都没有就返回 None。"""
    config = load_ai_config()
    api_key = (config.get("api_key") or "").strip() or (os.environ.get("LLM_API_KEY") or "").strip()
    if not api_key:
        return None

    if config.get("api_key"):
        enabled = bool(config.get("enabled", True))
    else:
        enabled = os.environ.get("LLM_ENABLED") == "1"
    if not enabled:
        return None

    return {
        "api_key": api_key,
        "base_url": (config.get("base_url") or os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).strip(),
        "model": (config.get("model") or os.environ.get("LLM_MODEL") or DEFAULT_MODEL).strip(),
    }


class LLMError(Exception):
    """带中文原因和 HTTP 状态码的调用错误，供登录页提示用。"""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.message = message
        self.status = status


def _post_chat(settings, messages, timeout, max_tokens=None, temperature=0.4):
    """向 OpenAI 兼容接口发一次请求，返回解析后的 JSON。失败抛 LLMError。"""
    body = {
        "model": settings["model"],
        "messages": messages,
        "temperature": temperature,
    }
    if max_tokens:
        body["max_tokens"] = max_tokens

    request = urllib.request.Request(
        settings["base_url"],
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer %s" % settings["api_key"],
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = ""
        try:
            detail = error.read().decode("utf-8", "ignore")[:200]
        except Exception:
            detail = ""
        if error.code in (401, 403):
            raise LLMError("Key 无效或没有调用权限（HTTP %s）" % error.code, error.code)
        if error.code == 404:
            raise LLMError("接口地址不对（HTTP 404），请检查接口地址", error.code)
        if error.code in (400, 422):
            raise LLMError("请求被拒绝（HTTP %s），多半是模型名/接入点写错：%s"
                           % (error.code, detail or "无返回信息"), error.code)
        if error.code == 429:
            raise LLMError("调用过于频繁或额度用尽（HTTP 429）", error.code)
        raise LLMError("接口返回 HTTP %s：%s" % (error.code, detail or "无返回信息"), error.code)
    except urllib.error.URLError as error:
        raise LLMError("连不上网络（%s）：可能是断网、防火墙拦截或接口地址不可达"
                       % getattr(error, "reason", error))
    except TimeoutError:
        raise LLMError("连接超时，可能断网或网络太慢")
    except ValueError:
        raise LLMError("接口返回的不是有效 JSON，可能该地址不是 OpenAI 兼容接口")


def verify_key(api_key, base_url, model, timeout=10):
    """拿最小请求验证 Key 是否真的能用。返回 (是否通过, 中文原因)。"""
    api_key = (api_key or "").strip()
    base_url = (base_url or "").strip()
    model = (model or "").strip()

    if not api_key:
        return False, "API Key 不能为空"
    if len(api_key) < 16:
        return False, "API Key 长度明显偏短，请检查是否复制完整"
    if not (base_url.startswith("http://") or base_url.startswith("https://")):
        return False, "接口地址必须以 http:// 或 https:// 开头"
    if not model:
        return False, "模型名不能为空（火山方舟要填接入点 ep- 开头的那串）"

    settings = {"api_key": api_key, "base_url": base_url, "model": model}
    try:
        payload = _post_chat(
            settings,
            [{"role": "user", "content": "回复两个字：可用"}],
            timeout=timeout,
            max_tokens=16,
        )
    except LLMError as error:
        return False, error.message

    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return False, "接口返回格式与 OpenAI 兼容格式不一致（缺少 choices[0].message.content）"

    if not str(content).strip():
        return False, "接口连通但返回内容为空"
    return True, "连通，模型已返回响应"


def call_llm(summary):
    """可选：调用在线大模型。没配置/调用失败返回 None（上层自动降级）。

    提示词不在代码里，而是读 app/ai_prompt.txt：改文件立即生效，无需重启。
    文件分 [system] / [user] 两段，用 {占位符} 注入本次成绩事实。
    """
    settings = resolve_llm_settings()
    if not settings:
        return None

    mapping = prompt_mapping(summary)
    system_text, user_text = split_prompt(load_prompt())
    messages = []
    if system_text:
        messages.append({"role": "system", "content": fill_prompt(system_text, mapping)})
    messages.append({"role": "user", "content": fill_prompt(user_text, mapping)})

    try:
        payload = _post_chat(
            settings,
            messages,
            timeout=12,
            max_tokens=200,
            temperature=0.3,
        )
        text = (payload["choices"][0]["message"]["content"] or "").strip()
        return text[:200] if text else None
    except Exception:                              # 网络/鉴权/格式任何问题都降级
        return None


def render_prompt(summary):
    """调试用：返回真正会发出去的两段提示词，方便人工核对。"""
    if not summary.get("tag"):                     # 与真正调用保持一致的判档
        summary["tag"] = pick_tag(summary)
    mapping = prompt_mapping(summary)
    system_text, user_text = split_prompt(load_prompt())
    return fill_prompt(system_text, mapping), fill_prompt(user_text, mapping)


def _clauses(text):
    """把评语切成小句：中文断句符号都当作分隔（含顿号，方便“数学与专业课二”同句共评）。"""
    pieces = []
    buffer = ""
    for char in text or "":
        if char in "。；;，,、！？!?\n":
            if buffer.strip():
                pieces.append(buffer.strip())
            buffer = ""
        else:
            buffer += char
    if buffer.strip():
        pieces.append(buffer.strip())
    return pieces


def sanity_check(text, summary):
    """核对模型输出是否和真实数据一致；不一致就不采用（返回 (是否通过, 原因)）。

    按“分句”判断褒贬：一句话里的褒贬词只作用于这句话里出现的科目，
    避免“语文表现较好；数学低于班均”这种一褒一贬的句子互相串味。

    三条硬规矩：
      1. 一个有效科都没有（全缺考/全未录入）时，正文必须写明“缺考/未录入”。
      2. 某科实际低于班级平均，正文却说它表现好/高于班均 -> 不采用。
      3. 某科实际高于班级平均，正文却说它薄弱/低于班均 -> 不采用。
    """
    if not text:
        return False, "模型返回空内容"

    subjects = summary.get("subjects") or []
    ok_subjects = [s for s in subjects
                   if s.get("status") == "ok" and isinstance(s.get("score"), (int, float))]

    # 1. 全缺考/全未录入却一句没提
    if not ok_subjects and "缺考" not in text and "未录入" not in text:
        return False, "该生所有科目均无有效成绩，正文却未提缺考/未录入"

    positive = ("表现较好", "较好", "优秀", "突出", "高于", "领先", "优势", "不错", "进步明显", "扎实")
    negative = ("低于", "薄弱", "偏弱", "不足", "落后", "较差", "需加强", "有待提高", "巩固")

    for clause in _clauses(text):
        mentioned = [s for s in subjects if s.get("name") and s["name"] in clause]
        if not mentioned:
            continue
        is_positive = any(word in clause for word in positive)
        is_negative = any(word in clause for word in negative)
        if is_positive and is_negative:      # 一句里褒贬都有，判不准，跳过这句
            continue
        if not is_positive and not is_negative:
            continue

        for subject in mentioned:
            name = subject["name"]
            status = subject.get("status")
            if status in ("absent", "missing"):
                if is_positive and "缺考" not in clause and "未录入" not in clause:
                    return False, "%s实际缺考/未录入，正文却写成表现好" % name
                continue

            avg = subject.get("class_avg")
            score = subject.get("score")
            if not isinstance(avg, (int, float)) or not isinstance(score, (int, float)):
                continue
            if is_positive and score < avg:
                return False, "%s实际低于班级平均，正文却写成表现好" % name
            if is_negative and score > avg:
                return False, "%s实际高于班级平均，正文却写成薄弱" % name

    return True, ""


def generate_comment(summary):
    """生成评语：优先在线模型，失败或“与数据不符”都降级为规则引擎。返回 (正文, 来源)。"""
    if not summary.get("tag"):                     # 提示词里要用到判档结果
        summary["tag"] = pick_tag(summary)
    text = call_llm(summary)
    if text:
        passed, reason = sanity_check(text, summary)
        if passed:
            return text, "llm"
        # 模型编得跟数据对不上：记下原因，改用规则引擎，绝不让错话进数据库
        summary["sanity_reason"] = reason
    return rule_comment(summary), "rule"

#====================================================================
# 文件 31：luopan\config.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\config.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是项目的“配置表”。数据库地址、端口、账号密码、上传大小限制、
# 及格线/优秀线等所有“参数”都集中写在这里，程序运行时从这里读参数。
# 配置值优先从项目根目录的 .env 文件读取，这样换电脑时不用改代码。
# ============================================================

import os
from pathlib import Path

# BASE_DIR：本文件所在文件夹（也就是 app 目录）的完整路径，后面用来定位 .env 和上传目录
BASE_DIR = Path(__file__).resolve().parent

# DATA_DIR：可写数据目录。
#   Windows / U 盘上就等于 BASE_DIR（配置文件跟着文件夹走）；
#   Android 版由 App 通过环境变量 LUOPAN_DATA_DIR 指到应用私有目录，
#   因为打包进 APK 的代码目录是只读的，写不了配置文件。
DATA_DIR = Path(os.getenv("LUOPAN_DATA_DIR") or BASE_DIR)


def _load_env_file() -> None:
    """读取项目根目录下的 .env 文件，把里面的“键=值”装进系统环境变量。

    这里自己写了一个最简单的解析器，不依赖第三方库，保证离线也能跑。
    """
    env_path = DATA_DIR / ".env"          # 拼出 .env 文件的完整路径
    if not env_path.exists():             # 如果没有 .env 文件，就直接返回（用下面的默认值）
        return
    # 逐行读取 .env 文件，按换行拆成一行一行
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()           # 去掉行首行尾的空格
        # 跳过空行、以 # 开头的注释行、以及没有等号的无效行
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)   # 只按第一个等号切成“键”和“值”两部分
        key = key.strip()                 # 去掉键两边的空格
        value = value.strip().strip('"').strip("'")  # 去掉值两边的空格和引号
        os.environ.setdefault(key, value) # 放进环境变量（如果环境里已有同名项就不覆盖）


# 本文件被导入时立刻执行一次，把 .env 里的配置读进环境变量
_load_env_file()


class Config:
    """集中存放所有配置项，程序通过 Config.配置名 来读取。"""

    # ---- Flask 网站相关设置 ----
    SECRET_KEY = os.getenv("SECRET_KEY", "")         # 会话加密密钥，给登录状态签名，防止被伪造
    SESSION_COOKIE_HTTPONLY = True                   # 禁止网页 JS 读取登录 Cookie，防篡改
    SESSION_COOKIE_SAMESITE = "Lax"                  # 限制 Cookie 跨站发送，提高安全性
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 上传文件最大 8MB（超过就拒绝）

    # ---- MySQL 数据库连接设置 ----
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")      # 数据库地址，本机就是 127.0.0.1
    DB_PORT = int(os.getenv("DB_PORT", "3306"))      # 数据库端口，MySQL 默认是 3306
    DB_USER = os.getenv("DB_USER", "root")           # 数据库登录账号
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")       # 数据库登录密码
    DB_NAME = os.getenv("DB_NAME", "xueqing_luopan") # 要连接的数据库名字
    DB_CHARSET = "utf8mb4"                           # 字符集，支持中文和 emoji

    # ---- 局域网自动同步（手机连同一 WiFi 时直接和电脑对数据） ----
    SYNC_TOKEN = os.getenv("SYNC_TOKEN", "gsa3AYVn4xhe10Bo")   # 同步口令：手机默认和电脑那份 .env 一致，改了要两端同步改
    SYNC_PORT = int(os.getenv("PORT", "5000"))  # 电脑端监听端口，手机要填同一个

    # ---- 业务规则：及格线 60%，优秀线 80% ----
    PASS_RATE = 0.60       # 得分率达到 60% 算及格
    EXCELLENT_RATE = 0.80  # 得分率达到 80% 算优秀

    # ---- 文件上传设置 ----
    UPLOAD_FOLDER = str(DATA_DIR / "instance" / "uploads")  # 上传文件保存到这个文件夹
    ALLOWED_EXTENSIONS = {"xlsx"}   # 只允许上传 xlsx 格式的成绩表

#====================================================================
# 文件 32：luopan\db.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\db.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“数据库管家”。所有跟 MySQL 打交道的活儿都从这里走：
# 建立连接、执行查询、拿结果、提交/回滚事务。
# 其他文件不用自己连数据库，直接调用这里的 query_all / query_one / execute 就行。
# ============================================================

from contextlib import contextmanager   # contextmanager：用来把一段代码包装成“可自动收尾”的工具

import pymysql                          # pymysql：Python 连接 MySQL 的库
from flask import current_app, g        # current_app：拿到当前网站配置；g：本次请求的临时储物盒
from pymysql.cursors import DictCursor  # DictCursor：让查询结果按“字段名=值”的字典形式返回


def get_db() -> pymysql.connections.Connection:
    """取得当前这次请求的数据库连接（同一个请求里反复用同一个连接，请求结束自动关闭）。"""
    if "db" not in g:   # 如果本次请求还没建过连接
        cfg = current_app.config   # 从网站配置里读出数据库参数
        # 用参数建立一条到 MySQL 的连接
        g.db = pymysql.connect(
            host=cfg["DB_HOST"],          # 数据库地址
            port=cfg["DB_PORT"],          # 端口
            user=cfg["DB_USER"],          # 账号
            password=cfg["DB_PASSWORD"],  # 密码
            database=cfg["DB_NAME"],      # 数据库名
            charset=cfg["DB_CHARSET"],     # 字符集
            cursorclass=DictCursor,       # 结果用字典形式返回
            autocommit=False,             # 关闭自动提交，由我们手动 commit（方便出错回滚）
        )
    return g.db   # 返回这次请求的连接（没有就新建，有就直接复用）


def close_db(exception=None) -> None:
    """请求结束后关闭数据库连接（由 Flask 自动调用）。"""
    db = g.pop("db", None)   # 从储物盒里取出连接，取到就删掉
    if db is not None:
        db.close()           # 真正关闭连接


def init_app(app) -> None:
    """把“请求结束自动关连接”这件事注册给网站，让 Flask 在每次请求收尾时调用 close_db。"""
    app.teardown_appcontext(close_db)


def query_all(sql: str, params=()):
    """查询多条记录：返回一个列表，里面是每一行数据（查列表、表格时用）。"""
    with get_db().cursor() as cursor:       # 拿到游标（执行 SQL 的工具），用完自动关
        cursor.execute(sql, params)         # 执行 SQL，params 是要填入的参数（防 SQL 注入）
        return cursor.fetchall()            # 取出全部结果行


def query_one(sql: str, params=()):
    """查询单条记录：只返回第一行（查一个账号、一条信息时用），没有结果返回 None。"""
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone()            # 只取第一行


def execute(sql: str, params=(), commit: bool = True) -> int:
    """执行“增、删、改”语句（插入/更新/删除），并自动提交。返回新插入行的编号。"""
    conn = get_db()                         # 取连接
    with conn.cursor() as cursor:
        affected = cursor.execute(sql, params)   # 执行语句，affected 是受影响的行数
        last_id = cursor.lastrowid               # 刚插入那一行的自增编号
    if commit:                              # 默认立即提交（把改动真正写进数据库）
        conn.commit()
    return last_id or affected              # 优先返回新编号，没有就返回受影响行数


def executemany(sql: str, rows, commit: bool = True) -> int:
    """批量执行同一条语句（比如一次插入很多行成绩），返回受影响的行数。"""
    conn = get_db()
    with conn.cursor() as cursor:
        affected = cursor.executemany(sql, rows)  # 用同一套参数模板循环执行多行
    if commit:
        conn.commit()
    return affected


@contextmanager
def transaction():
    """事务工具：把多条 SQL 捆成一捆，全部成功才提交，任何一条出错就整体回滚（撤回到操作前）。

    用法：
        with transaction() as cursor:
            cursor.execute(...)
    """
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            yield cursor        # 把游标交出去，让外面在里面执行 SQL
        conn.commit()           # 没出错：全部提交
    except Exception:
        conn.rollback()         # 出错了：撤销本次已做的所有改动
        raise                   # 再把错误抛出去，让上层知道

#====================================================================
# 文件 33：luopan\excel_io.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\excel_io.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“Excel 成绩表的管家”，管两件事：
# 1. 生成老师填写用的导入模板（带表头、分数范围校验、填写说明）；
# 2. 解析老师上传的成绩表，逐行校验学号、姓名、分数是否合法，
#    并把结果整理成网站能直接入库的格式。
# ============================================================

"""Excel 模板生成、成绩表解析与校验。"""
import secrets                         # secrets：生成随机文件名 token
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP  # 精确小数、四舍五入
from io import BytesIO                 # BytesIO：在内存里读写文件，方便直接把 Excel 发给浏览器
from pathlib import Path               # Path：拼文件路径

from openpyxl import Workbook, load_workbook                      # Workbook 新建表；load_workbook 读表
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # 表格样式
from openpyxl.worksheet.datavalidation import DataValidation      # 单元格下拉/范围校验

# 下面是表头、说明文字、边框的样式常量（颜色、字号、粗细）
HEADER_FILL = PatternFill("solid", fgColor="1D4ED8")        # 表头蓝底
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)      # 表头白色加粗字
NOTE_FONT = Font(color="475569", size=10)                   # 说明小字灰色
THIN = Side(style="thin", color="D9E2F3")                  # 细线边框颜色
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
# 这些写法都表示“缺考”，解析时统一识别
ABSENT_WORDS = {"缺考", "缺", "未考", "未参加", "未到", "-", "—", "/"}


def allowed_file(filename: str) -> bool:
    """判断上传文件是不是允许的 .xlsx 格式。"""
    return bool(filename) and filename.lower().endswith(".xlsx")


def _cell(row, index):
    """安全地取一行里第 index 列的值；越界或列不存在就返回 None。"""
    if index is None or index >= len(row):
        return None
    return row[index]


def _text(value) -> str:
    """把单元格内容转成去掉空格的字符串；整数浮点（如 85.0）转成整数字符串。"""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _score_decimal(raw):
    """解析一个分数单元格，返回 (分数, 是否缺考, 错误信息)。

    空白或“缺考”类写法按缺考处理；不是数字就返回错误信息。
    """
    if raw is None:
        return None, True, None
    if isinstance(raw, str):
        text = raw.strip()
        if not text:                       # 空白按缺考
            return None, True, None
        if text in ABSENT_WORDS:           # 缺考类写法按缺考
            return None, True, None
        raw = text
    try:
        value = Decimal(str(raw))
    except (InvalidOperation, ValueError):
        return None, False, f"“{raw}”不是有效数字"
    value = value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)  # 保留一位小数
    return float(value), False, None


def build_template(class_row, students, subject=None):
    """生成导入模板 Excel。subject 为 None 时是七科整班模板，否则是单科模板。"""
    wb = Workbook()
    ws = wb.active
    ws.title = "成绩表"

    # 表头：整班是七科，单科只有当前科目
    if subject is None:
        headers = ["学号", "姓名", "语文", "数学", "英语", "专业课一", "专业课二", "基础课一", "基础课二", "备注"]
    else:
        headers = ["学号", "姓名", subject["name"], "备注"]

    ws.append(headers)
    # 给表头这一行上颜色、字体、居中、边框
    for col_index, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_index)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER
    ws.row_dimensions[1].height = 24

    # 把本班学生逐行写进去（学号、姓名已填好，分数留空给老师填）
    for student in students:
        row = [student["student_no"], student["real_name"]]
        if subject is None:
            row.extend([None] * 7)         # 七科留空
        else:
            row.append(None)               # 单科留空
        row.append(None)                   # 备注列留空
        ws.append(row)

    # 设置各列宽度
    widths = [14, 12, 10, 10, 10, 12, 12, 12, 12, 20]
    for index, width in enumerate(widths[: len(headers)], start=1):
        ws.column_dimensions[ws.cell(row=1, column=index).column_letter].width = width
    ws.freeze_panes = "A2"                 # 冻结首行，下滑时表头不动

    # 给分数列加“0~满分”的范围校验，超范围 Excel 会提示
    max_row = max(2, len(students) + 1)
    if subject is None:
        from services import get_subjects
        subjects = get_subjects()
        for offset, item in enumerate(subjects):
            column = 3 + offset
            dv = DataValidation(
                type="decimal",
                operator="between",
                formula1="0",
                formula2=str(float(item["full_score"])),
                allow_blank=True,
                showErrorMessage=True,
                errorTitle="分数超出范围",
                error=f"{item['name']}满分为 {item['full_score']} 分，请填写 0~{item['full_score']} 之间的数字。",
            )
            ws.add_data_validation(dv)
            letter = ws.cell(row=1, column=column).column_letter
            dv.add(f"{letter}2:{letter}{max_row}")
    else:
        dv = DataValidation(
            type="decimal",
            operator="between",
            formula1="0",
            formula2=str(float(subject["full_score"])),
            allow_blank=True,
            showErrorMessage=True,
            errorTitle="分数超出范围",
            error=f"{subject['name']}满分为 {subject['full_score']} 分，请填写 0~{subject['full_score']} 之间的数字。",
        )
        ws.add_data_validation(dv)
        dv.add(f"C2:C{max_row}")

    # 另建一个“填写说明”工作表，写清填写规则
    notes = wb.create_sheet("填写说明")
    notes.column_dimensions["A"].width = 100
    lines = [
        f"学情罗盘 · 成绩导入说明（{class_row['name']}）",
        "",
        "1. 请勿修改“学号”“姓名”和表头，否则无法导入。",
        "2. 成绩保留一位小数，必须在 0 到该科满分之间。",
        "3. 成绩空白，或填写“缺考”“未考”“-”，系统按缺考处理，不计入平均分与及格率。",
        "4. 备注列可填写“病假”“事假”等，缺考时默认写“缺考”。",
        "5. 重复上传会覆盖该班该次考试对应科目的原有成绩。",
        "6. 上传文件必须包含本班全部在读学生，不能多也不能少。",
        "",
    ]
    if subject is None:
        lines.append("七科满分：语文/数学/英语/专业课一/专业课二 100 分，基础课一 130 分，基础课二 120 分。")
    else:
        lines.append(f"本次导入科目：{subject['name']}，满分 {subject['full_score']} 分。")
    for index, line in enumerate(lines, start=1):
        cell = notes.cell(row=index, column=1, value=line)
        cell.font = Font(bold=index == 1, size=13 if index == 1 else 10, color="1E3A8A" if index == 1 else "475569")
        cell.alignment = Alignment(wrap_text=True, vertical="top")

    # 把内存里的 Excel 存成字节流返回（直接发给浏览器下载）
    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream


def parse_workbook(file_stream, class_row, students, subject=None):
    """解析并校验老师上传的成绩表。

    students: 本班学生列表（含 student_no / real_name）
    subject: None 表示整班七科，否则为单科
    返回 {rows, errors, summary, subjects}
    """
    from services import get_subjects

    subjects = get_subjects()
    target_subjects = subjects if subject is None else [subject]
    required = ["学号", "姓名"] + [s["name"] for s in target_subjects]   # 必须有的表头
    optional = ["备注"]

    # 打开 Excel，打不开就返回错误
    try:
        wb = load_workbook(file_stream, read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001
        return {
            "rows": [],
            "errors": [{"row": 0, "message": f"无法读取 Excel 文件：{exc}"}],
            "summary": {},
            "subjects": target_subjects,
        }

    ws = wb[wb.sheetnames[0]] if wb.sheetnames else None
    if ws is None:
        return {
            "rows": [],
            "errors": [{"row": 0, "message": "Excel 中没有工作表"}],
            "summary": {},
            "subjects": target_subjects,
        }

    # 在前 10 行里找到第一个非空行作为表头
    header = None
    header_row_number = 0
    for row_number, row in enumerate(ws.iter_rows(min_row=1, max_row=10, values_only=True), start=1):
        if row and any(_text(v) for v in row):
            header = row
            header_row_number = row_number
            break

    if header is None:
        return {
            "rows": [],
            "errors": [{"row": 0, "message": "未找到表头，请使用系统下载的模板"}],
            "summary": {},
            "subjects": target_subjects,
        }

    # 建立“表头名 → 列号”的对照，并检查重复表头
    header_map = {}
    errors = []
    for index, value in enumerate(header):
        name = _text(value)
        if not name:
            continue
        if name in header_map:
            errors.append({"row": header_row_number, "message": f"表头“{name}”重复出现"})
        header_map[name] = index

    # 兼容旧模板：单科表头写成“成绩”时，映射到当前科目
    if (
        subject is not None
        and subject["name"] not in header_map
        and "成绩" in header_map
    ):
        header_map[subject["name"]] = header_map["成绩"]

    # 检查缺了哪些必需表头
    missing_headers = [name for name in required if name not in header_map]
    if missing_headers:
        errors.append(
            {
                "row": header_row_number,
                "message": "缺少表头：" + "、".join(missing_headers) + "，请使用系统模板",
            }
        )
    if errors:
        return {
            "rows": [],
            "errors": errors,
            "summary": {},
            "subjects": target_subjects,
        }

    student_map = {s["student_no"]: s for s in students}   # 学号 → 学生信息
    parsed_rows = []
    seen_numbers = set()                                    # 记录已出现的学号，查重
    # 从表头下一行开始逐行读
    for row_number, row in enumerate(
        ws.iter_rows(min_row=header_row_number + 1, values_only=True), start=header_row_number + 1
    ):
        if not row or not any(_text(v) for v in row):
            continue

        student_no = _text(_cell(row, header_map["学号"]))
        name = _text(_cell(row, header_map["姓名"]))
        if not student_no:
            errors.append({"row": row_number, "message": "学号为空"})
            continue
        if student_no in seen_numbers:
            errors.append({"row": row_number, "message": f"学号 {student_no} 在文件中重复"})
            continue
        seen_numbers.add(student_no)

        student = student_map.get(student_no)
        if student is None:
            errors.append({"row": row_number, "message": f"学号 {student_no} 不属于本班"})
            continue
        # 姓名和库中不一致也报错
        if name and name != student["real_name"]:
            errors.append(
                {
                    "row": row_number,
                    "message": f"学号 {student_no} 的姓名是“{student['real_name']}”，与文件中“{name}”不一致",
                }
            )
            continue

        remark = _text(_cell(row, header_map.get("备注"))) if "备注" in header_map else ""
        scores = {}
        absent_count = 0
        # 逐科目解析分数、校验范围
        for subject_item in target_subjects:
            raw = _cell(row, header_map[subject_item["name"]])
            value, absent, error = _score_decimal(raw)
            if error:
                errors.append(
                    {
                        "row": row_number,
                        "message": f"{student_no} {student['real_name']} 的{subject_item['name']}：{error}",
                    }
                )
                continue
            if not absent and value is not None:
                full = float(subject_item["full_score"])
                if value < 0 or value > full:
                    errors.append(
                        {
                            "row": row_number,
                            "message": f"{student_no} {student['real_name']} 的{subject_item['name']}得分 {value} 超出 0~{full}",
                        }
                    )
                    continue
            if absent:
                absent_count += 1
            scores[subject_item["id"]] = {
                "score": None if absent else value,
                "absent": absent,
                "remark": (remark or ("缺考" if absent else ""))[:100],
            }
        parsed_rows.append(
            {
                "student": student,
                "student_no": student_no,
                "name": student["real_name"],
                "scores": scores,
                "absent_count": absent_count,
            }
        )

    # 检查是否漏了本班学生
    missing_students = [s for s in students if s["student_no"] not in seen_numbers]
    if missing_students:
        sample = "、".join(
            f"{s['student_no']} {s['real_name']}" for s in missing_students[:10]
        )
        more = "" if len(missing_students) <= 10 else f" 等 {len(missing_students)} 人"
        errors.append(
            {
                "row": 0,
                "message": f"文件缺少本班学生：{sample}{more}，请下载最新模板后重新填写",
            }
        )

    # 汇总统计：人数、应到人数、缺考人数、成绩记录条数
    absent_total = sum(row["absent_count"] for row in parsed_rows)
    summary = {
        "student_count": len(parsed_rows),
        "expected_count": len(students),
        "absent_count": absent_total,
        "record_count": len(parsed_rows) * len(target_subjects),
    }
    wb.close()
    return {
        "rows": parsed_rows,
        "errors": errors,
        "summary": summary,
        "subjects": target_subjects,
    }


def save_upload(file_storage, upload_folder):
    """把上传文件保存成随机文件名，返回 (token, path, original_name)。
    随机名避免重名和直接猜到文件名。"""
    token = secrets.token_hex(16)
    folder = Path(upload_folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{token}.xlsx"
    file_storage.save(path)
    original = (file_storage.filename or "成绩表.xlsx").replace("\\", "/").split("/")[-1]
    original = "".join(ch for ch in original if ch.isprintable())[:200] or "成绩表.xlsx"
    return token, path, original


def remove_file(path):
    """删除临时上传文件，删不掉就忽略（不影响主流程）。"""
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        pass

#====================================================================
# 文件 34：luopan\pymysql\__init__.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\pymysql\__init__.py
#====================================================================

# ============================================================
# 【本文件是干什么的 · 只在手机端存在】
# 手机上没有 MySQL，用的是 SQLite。但项目里的 db.py、admin.py 都是按 pymysql 写的。
# 为了让这同一套代码在手机上也能跑，这里做了一个“长得像 pymysql 的壳”：
#   把 connect() / cursor() / execute() / commit() / rowcount / lastrowid
#   这些 pymysql 的用法，翻译成 SQLite 的等价操作。
# 这样 db.py 不用改一行代码，两边共用同一份逻辑。
#
# 关键翻译：
#   SQL 里的 %s 占位符  ->  SQLite 的 ?   （参数由 SQLite 自己做，不会有注入问题）
#   DictCursor          ->  每行返回 dict
#   异常类型            ->  pymysql.err.IntegrityError / OperationalError 等
# ============================================================

import os
import sqlite3
from decimal import Decimal
from datetime import date, datetime
from pathlib import Path


def _db_file():
    """手机端的数据库文件位置：优先用启动器传进来的 LUOPAN_DATA_DIR，否则用源码目录。"""
    data_dir = os.getenv("LUOPAN_DATA_DIR")
    base = Path(data_dir) if data_dir else Path(__file__).resolve().parent.parent
    return str(base / "luopan.db")


def _adapt(sql, params):
    """把 MySQL 风格的 SQL 和参数改成 SQLite 能吃的样子。"""
    sql = sql.replace("%%", "\x00PLACEHOLDER\x00").replace("%s", "?").replace("\x00PLACEHOLDER\x00", "%")
    return sql, tuple(_val(p) for p in (params or ()))


def _val(value):
    """参数类型转换：Decimal -> float，日期 -> 字符串，bool -> 0/1。"""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d %H:%M:%S") if isinstance(value, datetime) else value.strftime("%Y-%m-%d")
    if isinstance(value, bytes):
        return value
    return value


from . import err as errors   # noqa: E402  异常类型（IntegrityError 等）
from .cursors import Cursor, DictCursor   # noqa: E402


class Connection:
    """一条 SQLite 连接，但对外假装是 pymysql 的连接。"""

    def __init__(self, path=None):
        self._conn = sqlite3.connect(path or _db_file(), timeout=15, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")   # 打开外键约束，和 MySQL 行为一致
        self._closed = False

    def cursor(self, cursorclass=None):
        """拿一个游标（SQLite 游标装在 Cursor 壳里）。"""
        return Cursor(self._conn, dict_rows=True)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def begin(self):
        """pymysql 里手动开事务；SQLite 默认就是事务式的，这里什么都不做。"""
        return None

    def close(self):
        if not self._closed:
            self._conn.close()
            self._closed = True


def connect(**kwargs):
    """和 pymysql.connect(...) 同样调用方式，参数全部忽略，只保留数据库文件。"""
    return Connection(_db_file())


from . import connections   # noqa: E402,F401  让 pymysql.connections.Connection 这种写法能用

#====================================================================
# 文件 35：luopan\pymysql\connections.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\pymysql\connections.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# db.py 里有一句类型注解 `-> pymysql.connections.Connection`，
# Python 在定义函数时就会真的去取 pymysql.connections 这个模块，
# 所以必须存在同名子模块，否则一 import 就报错。这里只是把 Connection 挂过来。
# ============================================================

from . import Connection   # noqa: F401  真正的连接类定义在 __init__.py 里

#====================================================================
# 文件 36：luopan\pymysql\cursors.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\pymysql\cursors.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 兼容层的“游标”：pymysql 的 cursor 有 execute / executemany / fetchone /
# fetchall / rowcount / lastrowid，并且能 `with ... as cursor` 用。
# 这里用 SQLite 的游标实现同样的接口，查询结果统一返回 dict（相当于 DictCursor）。
# ============================================================

import sqlite3

from . import err


class Cursor:
    """把 SQLite 游标包装成 pymysql 游标的样子。"""

    def __init__(self, conn, dict_rows=True):
        self._conn = conn
        self._cur = conn.cursor()
        self.rowcount = 0          # 受影响的行数（UPDATE/DELETE 后用来判断有没有改到）
        self.lastrowid = None      # 刚插入那行的自增 id
        self._dict_rows = dict_rows

    # ---- 执行 ----
    def execute(self, sql, params=()):
        """执行一条 SQL；%s 占位符会被自动换成 SQLite 的 ?。"""
        from . import _adapt   # 局部导入，避免循环引用

        sql, params = _adapt(sql, params)
        try:
            self._cur.execute(sql, params)
        except sqlite3.Error as exc:
            raise err.translate(exc)
        self.rowcount = self._cur.rowcount if self._cur.rowcount is not None else 0
        self.lastrowid = self._cur.lastrowid
        return self.rowcount

    def executemany(self, sql, rows):
        """批量执行同一条 SQL。"""
        from . import _adapt

        sql, _ = _adapt(sql, ())
        total = 0
        try:
            for row in rows:
                self._cur.execute(sql, tuple(_adapt_row(row)) )
                total += 1
        except sqlite3.Error as exc:
            raise err.translate(exc)
        self.rowcount = total
        return total

    # ---- 取结果 ----
    def fetchone(self):
        row = self._cur.fetchone()
        return dict(row) if (row is not None and self._dict_rows) else row

    def fetchall(self):
        rows = self._cur.fetchall()
        return [dict(r) for r in rows] if self._dict_rows else rows

    def close(self):
        try:
            self._cur.close()
        except Exception:      # noqa: BLE001
            pass

    # ---- 支持 with 语法 ----
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


class DictCursor(Cursor):
    """pymysql.cursors.DictCursor 的同名替代：结果一律返回字典。"""

    def __init__(self, conn):
        super().__init__(conn, dict_rows=True)


def _adapt_row(row):
    """批量执行时每一行的参数转换（Decimal/日期 -> SQLite 能存的值）。"""
    from . import _val

    return tuple(_val(v) for v in row)

#====================================================================
# 文件 37：luopan\pymysql\err.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\pymysql\err.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 兼容层里的“异常类型”：pymysql 有 IntegrityError / OperationalError 等，
# 代码里会 `except pymysql.err.IntegrityError` 来捕获“重复插入”这类错误。
# 这里给出同名异常，并把 SQLite 的报错翻译过来，保证 except 能命中。
# ============================================================

class MySQLError(Exception):
    """所有数据库错误的父类（名字照抄 pymysql，代码里会用到）。"""


class OperationalError(MySQLError):
    """语句执行出错、表/字段不存在等。"""


class IntegrityError(MySQLError):
    """违反唯一约束、外键约束等。"""


class ProgrammingError(MySQLError):
    """SQL 写法有错。"""


class DataError(MySQLError):
    """数据本身不合法。"""


def translate(exc):
    """把 SQLite 的异常换成 pymysql 风格的异常，方便上层原样 except。"""
    import sqlite3

    text = str(exc)
    if isinstance(exc, sqlite3.IntegrityError):
        return IntegrityError(text)
    if isinstance(exc, sqlite3.ProgrammingError):
        return ProgrammingError(text)
    if isinstance(exc, sqlite3.DataError):
        return DataError(text)
    return OperationalError(text)

#====================================================================
# 文件 38：luopan\services.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\services.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 这是“业务查询与统计计算中心”。页面上看到的平均分、及格率、优秀率、
# 名次、分数段分布、历次考试趋势等数字，都由这里算出来。
# 规则：成绩在数据库里是一位小数；缺考的学生不计入平均分、及格率、优秀率。
# 其他文件（页面路由）不自己算，直接调用这里的函数拿结果。
# ============================================================

"""业务查询与统计计算。

所有分数在数据库中为 DECIMAL(5,1)，进入 Python 后统一转 float，
统计时缺考（is_absent=1）不计入平均分、及格率和优秀率。
"""
from collections import OrderedDict       # OrderedDict：保持插入顺序的字典
from datetime import date, datetime      # 日期时间类型

from db import query_all, query_one      # 从 db.py 导入“查全部/查一条”


# --------------------------------------------------------------------------
# 小工具：类型转换与格式化
# --------------------------------------------------------------------------
def to_float(value):
    """把数据库里的小数转成 Python 浮点数；空值原样返回 None。"""
    if value is None:
        return None
    return float(value)


def round1(value):
    """四舍五入保留一位小数（加一个极小值避免浮点误差，如 85.45 不被错误舍入）。"""
    return round(float(value) + 1e-9, 1)


def date_str(value):
    """把日期格式化成“年-月-日”字符串；空值返回空串。"""
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-   %m-%d")
    return str(value)


# --------------------------------------------------------------------------
# 科目 / 考试 / 班级 / 学生 / 老师 的基础查询
# --------------------------------------------------------------------------
def get_subjects():
    """查出全部科目（按显示顺序排列）。"""
    return query_all(
        "SELECT id, code, name, full_score, sort_order FROM subjects ORDER BY sort_order"
    )


def get_subject_map():
    """把科目列表转成“科目编号 → 科目信息”的字典，方便按编号快速查。"""
    return {row["id"]: row for row in get_subjects()}


def get_subject(subject_id):
    """按编号查单个科目。"""
    return query_one(
        "SELECT id, code, name, full_score, sort_order FROM subjects WHERE id = %s",
        (subject_id,),
    )


def total_full_score():
    """所有科目的满分总和（七科满分加起来），保留一位小数。"""
    return round(sum(float(s["full_score"]) for s in get_subjects()), 1)


def list_exams():
    """按考试日期从早到晚列出全部考试（供折线图横轴使用）。"""
    return query_all(
        "SELECT id, name, exam_date, term, remark FROM exams ORDER BY exam_date ASC, id ASC"
    )


def list_exams_desc():
    """考试按日期从晚到早排列（最新的在前）。"""
    return list(reversed(list_exams()))


def get_exam(exam_id):
    """按编号查单次考试信息。"""
    return query_one(
        "SELECT id, name, exam_date, term, remark FROM exams WHERE id = %s", (exam_id,)
    )


def latest_exam():
    """取最近一次考试（日期最新的那一场）。"""
    return query_one(
        "SELECT id, name, exam_date, term, remark FROM exams ORDER BY exam_date DESC, id DESC LIMIT 1"
    )


def get_class(class_id):
    """按编号查班级，并带出班主任姓名。"""
    return query_one(
        """SELECT c.*, u.real_name AS head_name
           FROM classes c LEFT JOIN users u ON u.id = c.head_teacher_id
           WHERE c.id = %s""",
        (class_id,),
    )


def list_classes():
    """列出全部班级，并统计每个班的在册学生人数。"""
    return query_all(
        """SELECT c.*, u.real_name AS head_name,
                  (SELECT COUNT(*) FROM students s WHERE s.class_id = c.id AND s.status = 1) AS student_count
           FROM classes c LEFT JOIN users u ON u.id = c.head_teacher_id
           ORDER BY c.grade, c.name"""
    )


def list_majors():
    """列出所有不同的专业名称（去重）。"""
    return query_all(
        "SELECT DISTINCT major FROM classes WHERE major IS NOT NULL AND major <> '' ORDER BY major"
    )


def get_student(student_id):
    """按学生记录编号查学生，带出班级名、年级、专业。"""
    return query_one(
        """SELECT s.*, u.real_name, u.username, c.name AS class_name, c.grade, c.major
           FROM students s
           JOIN users u ON u.id = s.user_id
           JOIN classes c ON c.id = s.class_id
           WHERE s.id = %s""",
        (student_id,),
    )


def get_student_by_user(user_id):
    """按登录账号编号查对应学生（学生登录后用它找到自己）。"""
    return query_one(
        """SELECT s.*, u.real_name, u.username, c.name AS class_name, c.grade, c.major,
                  c.allow_student_view
           FROM students s
           JOIN users u ON u.id = s.user_id
           JOIN classes c ON c.id = s.class_id
           WHERE s.user_id = %s""",
        (user_id,),
    )


def class_students(class_id):
    """列出某班所有在册学生（学号、性别、姓名），按学号排序。"""
    return query_all(
        """SELECT s.id, s.student_no, s.gender, u.real_name
           FROM students s JOIN users u ON u.id = s.user_id
           WHERE s.class_id = %s AND s.status = 1
           ORDER BY s.student_no""",
        (class_id,),
    )


def list_teachers():
    """列出全部老师，带出是否班主任、任课安排数量。"""
    return query_all(
        """SELECT u.id, u.username, u.real_name, u.is_active,
                  (SELECT c.name FROM classes c WHERE c.head_teacher_id = u.id) AS head_class,
                  (SELECT COUNT(*) FROM teaching_assignments ta WHERE ta.teacher_id = u.id) AS assignment_count
           FROM users u WHERE u.role = 'teacher'
           ORDER BY u.username"""
    )


def get_teacher(teacher_id):
    """按编号查老师。"""
    return query_one(
        "SELECT id, username, real_name, is_active FROM users WHERE id = %s AND role = 'teacher'",
        (teacher_id,),
    )


def get_teacher_assignments(teacher_id):
    """查某位老师的任课安排：教哪个班、哪门课、满分多少。"""
    return query_all(
        """SELECT ta.id, ta.class_id, ta.subject_id,
                  c.name AS class_name, s.name AS subject_name, s.full_score
           FROM teaching_assignments ta
           JOIN classes c ON c.id = ta.class_id
           JOIN subjects s ON s.id = ta.subject_id
           WHERE ta.teacher_id = %s
           ORDER BY c.name, s.sort_order""",
        (teacher_id,),
    )


def teacher_head_classes(teacher_id):
    """查这位老师当班主任的班级。"""
    return query_all(
        "SELECT id, name, grade, major FROM classes WHERE head_teacher_id = %s ORDER BY name",
        (teacher_id,),
    )


def teacher_scopes(teacher_id):
    """返回这位老师能管理的班级范围（权限边界）。

    返回格式：{class_id: {class_id, class_name, is_head, subjects:[...]}}
    班主任对本班全部科目有权；任课教师只对自己教的科目有权。
    """
    scopes = OrderedDict()
    # 先把班主任所带班级登记进来（is_head=True）
    for cls in teacher_head_classes(teacher_id):
        scopes[cls["id"]] = {
            "class_id": cls["id"],
            "class_name": cls["name"],
            "grade": cls["grade"],
            "major": cls["major"],
            "is_head": True,
            "subjects": [],
        }
    # 再读取任课安排，把所教科目挂到对应班级
    rows = query_all(
        """SELECT ta.class_id, c.name AS class_name, c.grade, c.major,
                  ta.subject_id, s.name AS subject_name, s.full_score, s.sort_order
           FROM teaching_assignments ta
           JOIN classes c ON c.id = ta.class_id
           JOIN subjects s ON s.id = ta.subject_id
           WHERE ta.teacher_id = %s
           ORDER BY c.name, s.sort_order""",
        (teacher_id,),
    )
    for row in rows:
        scope = scopes.setdefault(
            row["class_id"],
            {
                "class_id": row["class_id"],
                "class_name": row["class_name"],
                "grade": row["grade"],
                "major": row["major"],
                "is_head": False,
                "subjects": [],
            },
        )
        scope["subjects"].append(
            {
                "id": row["subject_id"],
                "name": row["subject_name"],
                "full_score": float(row["full_score"]),
            }
        )
    return scopes


def teacher_scope(teacher_id, class_id):
    """取这位老师对某个班的权限范围；没有就返回 None。"""
    return teacher_scopes(teacher_id).get(class_id)


def is_head_teacher(teacher_id, class_id):
    """判断这位老师是不是这个班的班主任。"""
    return bool(
        query_one(
            "SELECT 1 AS ok FROM classes WHERE id = %s AND head_teacher_id = %s",
            (class_id, teacher_id),
        )
    )


def can_edit_subject(teacher_id, class_id, subject_id):
    """判断老师能不能改某班某科成绩：班主任放行；任课教师需有该科任教记录。"""
    if is_head_teacher(teacher_id, class_id):
        return True
    return bool(
        query_one(
            """SELECT 1 AS ok FROM teaching_assignments
               WHERE teacher_id = %s AND class_id = %s AND subject_id = %s""",
            (teacher_id, class_id, subject_id),
        )
    )


def teacher_recent_imports(teacher_id, limit=8):
    """查这位老师最近的成绩导入记录（默认最近 8 条），按时间倒序。"""
    return query_all(
        """SELECT il.*, e.name AS exam_name, c.name AS class_name, s.name AS subject_name
           FROM import_logs il
           JOIN exams e ON e.id = il.exam_id
           JOIN classes c ON c.id = il.class_id
           LEFT JOIN subjects s ON s.id = il.subject_id
           WHERE il.teacher_id = %s
           ORDER BY il.created_at DESC, il.id DESC
           LIMIT %s""",
        (teacher_id, limit),
    )


# --------------------------------------------------------------------------
# 成绩矩阵：把某班某次考试的全部学生 × 全部科目读成一张表
# --------------------------------------------------------------------------
def class_matrix(class_id, exam_id):
    """一次取回某班某次考试“全部学生 × 全部科目”的成绩矩阵，并算好总分、名次。"""
    subjects = get_subjects()
    rows = query_all(
        """SELECT st.id AS student_id, st.student_no, u.real_name,
                  sub.id AS subject_id, sc.id AS score_id,
                  sc.score, sc.is_absent, sc.remark
           FROM students st
           JOIN users u ON u.id = st.user_id
           CROSS JOIN subjects sub
           LEFT JOIN scores sc
                  ON sc.student_id = st.id AND sc.subject_id = sub.id AND sc.exam_id = %s
           WHERE st.class_id = %s AND st.status = 1
           ORDER BY st.student_no, sub.sort_order""",
        (exam_id, class_id),
    )
    students = OrderedDict()
    # 把查询结果按学生归组，初步整理每人的各科成绩
    for row in rows:
        student = students.get(row["student_id"])
        if student is None:
            student = {
                "id": row["student_id"],
                "student_no": row["student_no"],
                "name": row["real_name"],
                "scores": {},
                "total": 0.0,
                "absent_count": 0,
                "missing_count": 0,
                "complete": False,
                "rank": None,
            }
            students[row["student_id"]] = student
        recorded = row["score_id"] is not None       # 是否真的有成绩记录
        absent = bool(row["is_absent"]) if recorded else False
        score = to_float(row["score"]) if recorded and not absent else None
        student["scores"][row["subject_id"]] = {
            "score": score,
            "absent": absent,
            "recorded": recorded,
            "remark": row["remark"] or "",
        }

    subject_ids = [s["id"] for s in subjects]
    # 逐人累加总分，统计缺考/未录入门数，并判断是否七科齐全
    for student in students.values():
        total = 0.0
        absent_count = 0
        missing_count = 0
        for subject_id in subject_ids:
            item = student["scores"][subject_id]
            if not item["recorded"]:
                missing_count += 1
            elif item["absent"]:
                absent_count += 1
            else:
                total += item["score"]
        student["total"] = round1(total)
        student["absent_count"] = absent_count
        student["missing_count"] = missing_count
        student["complete"] = absent_count == 0 and missing_count == 0

    # 只有七科齐全（无缺考、无未录入）的学生才参与总分排名；同分并列同名次
    ranked = sorted(
        [s for s in students.values() if s["complete"]],
        key=lambda s: (-s["total"], s["student_no"]),
    )
    previous_total = None
    current_rank = 0
    for index, student in enumerate(ranked, start=1):
        if previous_total is None or student["total"] != previous_total:
            current_rank = index
            previous_total = student["total"]
        student["rank"] = current_rank

    return {
        "class_id": class_id,
        "exam_id": exam_id,
        "subjects": subjects,
        "students": list(students.values()),
    }


def _rerank_students(students):
    """按总分重新计算名次（用于把多个班合并成专业阶段后重排）。"""
    for student in students:
        student["rank"] = None
    ranked = sorted(
        [s for s in students if s["complete"]],
        key=lambda s: (-s["total"], s["student_no"]),
    )
    previous_total = None
    current_rank = 0
    for index, student in enumerate(ranked, start=1):
        if previous_total is None or student["total"] != previous_total:
            current_rank = index
            previous_total = student["total"]
        student["rank"] = current_rank


def classes_by_major(major, grade=None):
    """取同年级、同专业的班级；“未设置”专业不参与专业阶段统计。"""
    if not major or major == "未设置":
        return []
    sql = "SELECT id, name, grade, major FROM classes WHERE major = %s"
    params = [major]
    if grade is not None:
        sql += " AND grade = %s"
        params.append(grade or "")
    sql += " ORDER BY name"
    return query_all(sql, tuple(params))


def major_matrix(major, exam_id, grade=None):
    """把同年级、同专业的所有班级合并到一张表，并按专业阶段重新排名。"""
    classes = classes_by_major(major, grade)
    subjects = get_subjects()
    students = []
    for cls in classes:
        matrix = class_matrix(cls["id"], exam_id)
        for student in matrix["students"]:
            item = dict(student)
            item["class_id"] = cls["id"]
            item["class_name"] = cls["name"]
            students.append(item)
    _rerank_students(students)
    return {
        "class_id": None,
        "exam_id": exam_id,
        "major": major,
        "grade": grade,
        "classes": classes,
        "subjects": subjects,
        "students": students,
    }


def major_summary(major, exam_id, grade=None):
    """专业阶段汇总：班级数、学生数，以及整体统计结果。"""
    matrix = major_matrix(major, exam_id, grade)
    return {
        "major": major,
        "grade": grade,
        "classes": matrix["classes"],
        "class_count": len(matrix["classes"]),
        "student_count": len(matrix["students"]),
        "matrix": matrix,
        "total": total_stats(matrix),
    }


def major_class_ranking(major, exam_id, subject_id=None, grade=None):
    """同专业各班按总分平均分（或指定科目平均分）排名。"""
    rows = []
    for cls in classes_by_major(major, grade):
        matrix = class_matrix(cls["id"], exam_id)
        if subject_id is None:
            stat = total_stats(matrix)
            average = stat["average"]
            count = stat["count"]
        else:
            stat = subject_stats(matrix, subject_id)
            average = stat["average"] if stat else None
            count = stat["count"] if stat else 0
        rows.append(
            {
                "class_id": cls["id"],
                "class_name": cls["name"],
                "average": average,
                "count": count,
                "student_count": len(matrix["students"]),
                "rank": None,
            }
        )
    # 按平均分从高到低排，同分并列同名次
    ranked = [row for row in rows if row["average"] is not None]
    ranked.sort(key=lambda row: (-row["average"], row["class_name"]))
    previous = None
    current = 0
    for index, row in enumerate(ranked, start=1):
        if previous is None or row["average"] != previous:
            current = index
            previous = row["average"]
        row["rank"] = current
    rows.sort(key=lambda row: (row["rank"] is None, row["rank"] or 0, row["class_name"]))
    return {"rows": rows, "subject_id": subject_id, "grade": grade}


def major_trend_data(major, grade=None):
    """同专业各科平均得分率、平均分、总分平均分随每次考试的变化（专业阶段趋势图）。"""
    exams = list_exams()
    subjects = get_subjects()
    result = {
        "major": major,
        "grade": grade,
        "x": [exam["name"] for exam in exams],
        "exam_dates": [date_str(exam["exam_date"]) for exam in exams],
        "subjects": [
            {
                "id": s["id"],
                "name": s["name"],
                "full_score": float(s["full_score"]),
                "rates": [],
                "averages": [],
            }
            for s in subjects
        ],
        "total_average": [],
        "valid_counts": [],
    }
    for exam in exams:
        matrix = major_matrix(major, exam["id"], grade)
        for subject_item in result["subjects"]:
            stat = subject_stats(matrix, subject_item["id"])
            if stat["average"] is None:
                subject_item["rates"].append(None)
                subject_item["averages"].append(None)
            else:
                subject_item["rates"].append(
                    round(stat["average"] / subject_item["full_score"] * 100, 1)
                )
                subject_item["averages"].append(stat["average"])
        total = total_stats(matrix)
        result["total_average"].append(total["average"])
        result["valid_counts"].append(total["count"])
    return result


def student_major_data(student_id, exam_id, major, grade=None):
    """取某学生在专业阶段里的位置：本人成绩、各科统计、整体统计。"""
    matrix = major_matrix(major, exam_id, grade)
    student = next((s for s in matrix["students"] if s["id"] == student_id), None)
    if student is None:
        return None
    stats = {s["id"]: subject_stats(matrix, s["id"]) for s in matrix["subjects"]}
    return {
        "matrix": matrix,
        "student": student,
        "stats": stats,
        "total": total_stats(matrix),
        "class_count": len(matrix["classes"]),
        "student_count": len(matrix["students"]),
        "grade": grade,
    }


def filter_matrix_subjects(matrix, subject_ids):
    """只保留指定科目，用于任课教师只看到自己教的科目（数据隔离）。"""
    allowed = set(subject_ids)
    subjects = [s for s in matrix["subjects"] if s["id"] in allowed]
    students = []
    for student in matrix["students"]:
        row = {
            "id": student["id"],
            "student_no": student["student_no"],
            "name": student["name"],
            "scores": {sid: item for sid, item in student["scores"].items() if sid in allowed},
            "total": 0.0,
            "absent_count": 0,
            "missing_count": 0,
            "complete": False,
            "rank": None,
        }
        total = 0.0
        absent = 0
        missing = 0
        for sid in allowed:
            item = row["scores"].get(sid)
            if item is None or not item["recorded"]:
                missing += 1
            elif item["absent"]:
                absent += 1
            else:
                total += item["score"]
        row["total"] = round1(total)
        row["absent_count"] = absent
        row["missing_count"] = missing
        row["complete"] = absent == 0 and missing == 0 and bool(allowed)
        students.append(row)
    return {
        "class_id": matrix["class_id"],
        "exam_id": matrix["exam_id"],
        "subjects": subjects,
        "students": students,
    }


def band_counts(values, full_score):
    """按得分率把人数分成 4 段：<60%、60~80%、80~90%、≥90%。"""
    bands = [0, 0, 0, 0]
    full = float(full_score) or 1.0
    for value in values:
        rate = float(value) / full
        if rate < 0.60:
            bands[0] += 1
        elif rate < 0.80:
            bands[1] += 1
        elif rate < 0.90:
            bands[2] += 1
        else:
            bands[3] += 1
    return bands


def subject_stats(matrix, subject_id):
    """统计某一科：平均分、最高/最低、及格率、优秀率、分数段人数、缺考/未录入数。"""
    subject = next((s for s in matrix["subjects"] if s["id"] == subject_id), None)
    if subject is None:
        return None
    full = float(subject["full_score"])
    values = []
    absent = 0
    missing = 0
    for student in matrix["students"]:
        item = student["scores"].get(subject_id)
        if item is None or not item["recorded"]:
            missing += 1
        elif item["absent"]:
            absent += 1
        else:
            values.append(float(item["score"]))
    count = len(values)
    average = round1(sum(values) / count) if count else None
    # 及格：得分 ≥ 满分×60%；优秀：≥ 满分×80%
    pass_rate = round(sum(1 for v in values if v >= full * 0.60) / count * 100, 1) if count else 0.0
    excellent_rate = round(sum(1 for v in values if v >= full * 0.80) / count * 100, 1) if count else 0.0
    return {
        "subject": subject,
        "count": count,
        "absent": absent,
        "missing": missing,
        "average": average,
        "max": round1(max(values)) if values else None,
        "min": round1(min(values)) if values else None,
        "pass_rate": pass_rate,
        "excellent_rate": excellent_rate,
        "distribution": {
            "absent": absent,
            "missing": missing,
            "bands": band_counts(values, full),
            "total": count + absent + missing,
        },
    }


def total_stats(matrix):
    """总分统计：只有七科齐全的学生参与总分平均、最高最低、及格率、优秀率。"""
    subjects = matrix["subjects"]
    full = sum(float(s["full_score"]) for s in subjects)
    valid = [s for s in matrix["students"] if s["complete"]]
    values = [s["total"] for s in valid]
    count = len(values)
    absent_students = sum(1 for s in matrix["students"] if s["absent_count"] > 0)
    missing_students = sum(
        1 for s in matrix["students"] if s["missing_count"] > 0 and s["absent_count"] == 0
    )
    pass_rate = round(sum(1 for v in values if v >= full * 0.60) / count * 100, 1) if count else 0.0
    excellent_rate = round(sum(1 for v in values if v >= full * 0.80) / count * 100, 1) if count else 0.0
    return {
        "full_score": round1(full),
        "class_size": len(matrix["students"]),
        "count": count,
        "absent_students": absent_students,
        "missing_students": missing_students,
        "average": round1(sum(values) / count) if count else None,
        "max": round1(max(values)) if values else None,
        "min": round1(min(values)) if values else None,
        "pass_rate": pass_rate,
        "excellent_rate": excellent_rate,
        "distribution": {
            "absent": absent_students,
            "missing": missing_students,
            "bands": band_counts(values, full),
            "total": len(matrix["students"]),
        },
    }


def class_average_rates(matrix):
    """各科平均分与平均得分率（供班级各科对比图）。"""
    rates = []
    averages = []
    for subject in matrix["subjects"]:
        stat = subject_stats(matrix, subject["id"])
        rates.append(stat["average"] and round(stat["average"] / float(subject["full_score"]) * 100, 1) or 0)
        averages.append(stat["average"] or 0)
    return {"rates": rates, "averages": averages}


def subject_rank(matrix, subject_id):
    """某一科的班内名次：按分数从高到低排，同分并列，返回“学生编号→名次”。"""
    rows = []
    for student in matrix["students"]:
        item = student["scores"].get(subject_id)
        if item and item["recorded"] and not item["absent"]:
            rows.append((student["id"], float(item["score"]), student["student_no"]))
    rows.sort(key=lambda item: (-item[1], item[2]))
    ranks = {}
    previous = None
    current = 0
    for index, (student_id, score, _) in enumerate(rows, start=1):
        if previous is None or score != previous:
            current = index
            previous = score
        ranks[student_id] = current
    return ranks


# --------------------------------------------------------------------------
# 趋势与个人数据
# --------------------------------------------------------------------------
def class_trend_data(class_id):
    """某班历次考试：各科平均得分率、平均分、总分平均分的变化（班级趋势图）。"""
    exams = list_exams()
    subjects = get_subjects()
    result = {
        "x": [exam["name"] for exam in exams],
        "exam_dates": [date_str(exam["exam_date"]) for exam in exams],
        "subjects": [
            {"id": s["id"], "name": s["name"], "full_score": float(s["full_score"]), "rates": [], "averages": []}
            for s in subjects
        ],
        "total_average": [],
        "valid_counts": [],
    }
    for exam in exams:
        matrix = class_matrix(class_id, exam["id"])
        for subject_item in result["subjects"]:
            stat = subject_stats(matrix, subject_item["id"])
            if stat["average"] is None:
                subject_item["rates"].append(None)
                subject_item["averages"].append(None)
            else:
                subject_item["rates"].append(
                    round(stat["average"] / subject_item["full_score"] * 100, 1)
                )
                subject_item["averages"].append(stat["average"])
        total = total_stats(matrix)
        result["total_average"].append(total["average"])
        result["valid_counts"].append(total["count"])
    return result


def student_history(student_id, class_id, major=None, grade=None):
    """某学生历次考试记录：本人成绩、班级平均分，以及专业阶段名次（若有）。"""
    history = []
    for exam in list_exams():
        matrix = class_matrix(class_id, exam["id"])
        student = next((s for s in matrix["students"] if s["id"] == student_id), None)
        if student is None:
            continue
        total = total_stats(matrix)
        major_rank = None
        major_average = None
        major_size = None
        if major:
            major_data = major_matrix(major, exam["id"], grade)
            major_student = next(
                (s for s in major_data["students"] if s["id"] == student_id), None
            )
            if major_student is not None:
                major_rank = major_student["rank"]
                major_total = total_stats(major_data)
                major_average = major_total["average"]
                major_size = len(major_data["students"])
        history.append(
            {
                "exam": exam,
                "student": student,
                "class_average": total["average"],
                "valid_count": total["count"],
                "class_size": total["class_size"],
                "major_rank": major_rank,
                "major_average": major_average,
                "major_size": major_size,
            }
        )
    return history


def student_exam_data(student_id, exam_id, class_id):
    """某学生单次考试详情：本人各科成绩、各科统计、班级平均。"""
    matrix = class_matrix(class_id, exam_id)
    student = next((s for s in matrix["students"] if s["id"] == student_id), None)
    if student is None:
        return None
    stats = {s["id"]: subject_stats(matrix, s["id"]) for s in matrix["subjects"]}
    return {
        "matrix": matrix,
        "student": student,
        "stats": stats,
        "total": total_stats(matrix),
        "class_rates": class_average_rates(matrix),
    }


def student_trend_data(student_id, class_id, major=None, grade=None):
    """某学生历次考试趋势：本人成绩、班级平均分、专业平均分（个人趋势图）。"""
    exams = list_exams()
    subjects = get_subjects()
    data = {
        "x": [exam["name"] for exam in exams],
        "exam_dates": [date_str(exam["exam_date"]) for exam in exams],
        "subjects": [
            {
                "id": s["id"],
                "name": s["name"],
                "full_score": float(s["full_score"]),
                "own": [],
                "average": [],
                "major_average": [],
                "absent": [],
            }
            for s in subjects
        ],
        "total": {
            "own": [],
            "average": [],
            "major_average": [],
            "absent": [],
            "full_score": total_full_score(),
        },
    }
    for exam in exams:
        matrix = class_matrix(class_id, exam["id"])
        student = next((s for s in matrix["students"] if s["id"] == student_id), None)
        if student is None:
            continue
        major_data = major_matrix(major, exam["id"], grade) if major else None
        for subject_item in data["subjects"]:
            sid = subject_item["id"]
            item = student["scores"][sid]
            if item["recorded"] and item["absent"]:
                subject_item["own"].append(0)
                subject_item["absent"].append(len(subject_item["own"]) - 1)
            elif item["recorded"]:
                subject_item["own"].append(float(item["score"]))
            else:
                subject_item["own"].append(None)
            stat = subject_stats(matrix, sid)
            subject_item["average"].append(stat["average"])
            major_stat = subject_stats(major_data, sid) if major_data else None
            subject_item["major_average"].append(major_stat["average"] if major_stat else None)
        total = total_stats(matrix)
        if student["absent_count"] > 0:
            data["total"]["own"].append(0)
            data["total"]["absent"].append(len(data["total"]["own"]) - 1)
        elif student["complete"]:
            data["total"]["own"].append(student["total"])
        else:
            data["total"]["own"].append(None)
        data["total"]["average"].append(total["average"])
        major_total = total_stats(major_data) if major_data else None
        data["total"]["major_average"].append(major_total["average"] if major_total else None)
    return data


# --------------------------------------------------------------------------
# 管理端统计
# --------------------------------------------------------------------------
def admin_counts():
    """首页统计卡片：老师数、学生数、班级数、考试数、成绩条数。"""
    return {
        "teachers": query_one("SELECT COUNT(*) AS n FROM users WHERE role = 'teacher'")["n"],
        "students": query_one("SELECT COUNT(*) AS n FROM students WHERE status = 1")["n"],
        "classes": query_one("SELECT COUNT(*) AS n FROM classes")["n"],
        "exams": query_one("SELECT COUNT(*) AS n FROM exams")["n"],
        "scores": query_one("SELECT COUNT(*) AS n FROM scores")["n"],
    }


def list_exams_with_counts():
    """列出全部考试，并带出每场的成绩条数和参加人数。"""
    return query_all(
        """SELECT e.*,
                  COUNT(sc.id) AS score_count,
                  COUNT(DISTINCT sc.student_id) AS student_count
           FROM exams e LEFT JOIN scores sc ON sc.exam_id = e.id
           GROUP BY e.id
           ORDER BY e.exam_date DESC, e.id DESC"""
    )


def list_students(class_id=None, keyword=None):
    """按班级、关键词（学号或姓名）筛选学生列表。"""
    sql = """SELECT s.id, s.student_no, s.gender, s.status, s.class_id,
                    u.real_name, u.username, c.name AS class_name
             FROM students s
             JOIN users u ON u.id = s.user_id
             JOIN classes c ON c.id = s.class_id
             WHERE 1 = 1"""
    params = []
    if class_id:
        sql += " AND s.class_id = %s"
        params.append(class_id)
    if keyword:
        sql += " AND (s.student_no LIKE %s OR u.real_name LIKE %s)"
        like = f"%{keyword}%"
        params.extend([like, like])
    sql += " ORDER BY c.name, s.student_no"
    return query_all(sql, tuple(params))


def exam_score_count(exam_id):
    """某场考试已录入的成绩条数。"""
    row = query_one("SELECT COUNT(*) AS n FROM scores WHERE exam_id = %s", (exam_id,))
    return row["n"] if row else 0


# --------------------------------------------------------------------------
# 学情标签与荣誉记录
# --------------------------------------------------------------------------
REMARK_TAGS = ["拔尖", "稳步", "中等", "待提升", "预警"]   # 五档标签固定顺序


def class_remark_distribution(class_id, exam_id):
    """本班本次考试各学情标签的人数，按固定五档顺序返回（供环形图）。

    只统计“已通过审批”的评语：AI 生成的草稿在班主任审批前不进环形图。
    """
    rows = query_all(
        """SELECT r.tag AS tag, COUNT(*) AS n
           FROM student_remarks r
           JOIN students s ON s.id = r.student_id
           WHERE s.class_id = %s AND r.exam_id = %s AND r.review_status = '已通过'
           GROUP BY r.tag""",
        (class_id, exam_id),
    )
    count_by_tag = {row["tag"]: int(row["n"]) for row in rows}
    return [{"name": tag, "value": count_by_tag.get(tag, 0)} for tag in REMARK_TAGS]


def class_honors(class_id, exam_id, limit=30):
    """本班本次考试的奖惩荣誉记录，按记录倒序取最近若干条。"""
    return query_all(
        """SELECT h.id, h.category, h.title, h.description, h.created_at,
                  u.real_name AS student_name, s.student_no
           FROM honors h
           JOIN students s ON s.id = h.student_id
           JOIN users u ON u.id = s.user_id
           WHERE s.class_id = %s AND h.exam_id = %s
           ORDER BY h.id DESC
           LIMIT %s""",
        (class_id, exam_id, limit),
    )


def subject_rate_compare(matrix):
    """各科平均得分率对比：返回科目名和得分率(%)，按得分率从高到低排。"""
    items = []
    for subject in matrix["subjects"]:
        stat = subject_stats(matrix, subject["id"])
        if stat["average"] is not None:
            rate = stat["average"] / float(subject["full_score"]) * 100
        else:
            rate = 0
        items.append({"name": subject["name"], "rate": round(rate, 1)})
    items.sort(key=lambda item: item["rate"], reverse=True)
    return items

#====================================================================
# 文件 39：luopan\sync_client.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\sync_client.py
#====================================================================

# ============================================================
# 【本文件是干什么的 · 只在手机端使用】
# 手机连同一个 WiFi 时，直接和电脑版对数据，不用再插数据线：
#   1) 保存「电脑地址 + 端口 + 同步口令」（存在本地 SQLite 的一张表里）；
#   2) sync_now()：先 GET /sync-api/pull 把电脑的数据包拉下来合并进本地，
#      再 POST /sync-api/push 把本机数据包推给电脑合并；
#   3) auto_sync_async()：每次改完成绩/评语后在后台线程静默同步一次。
# 合并规则和电脑端完全一样（都调用 sync_merge.merge_package）。
# ============================================================

import json
import os
import sqlite3
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from db import query_all, transaction
from sync_merge import build_package, merge_package

_SETTINGS_DDL = """
CREATE TABLE IF NOT EXISTS sync_peer (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  host TEXT, port INTEGER, token TEXT,
  last_time TEXT, last_result TEXT
)
"""


def _db_path():
    """和主数据库同一个文件（手机端在 App 私有目录里）。"""
    data_dir = os.getenv("LUOPAN_DATA_DIR")
    if data_dir:
        return str(Path(data_dir) / "luopan.db")
    return str(Path(__file__).resolve().parent / "luopan.db")


def _raw_conn():
    """直接在后台线程里用的 SQLite 连接（不依赖 Flask 的请求上下文）。"""
    conn = sqlite3.connect(_db_path(), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute(_SETTINGS_DDL)
    return conn


def get_peer():
    """读出已保存的电脑地址；没配过就返回 None。"""
    conn = _raw_conn()
    try:
        row = conn.execute("SELECT * FROM sync_peer WHERE id = 1").fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def save_peer(host, port, token):
    """保存电脑地址与口令（只会有一条记录，重复保存就是覆盖）。"""
    conn = _raw_conn()
    try:
        conn.execute(
            "INSERT INTO sync_peer (id, host, port, token) VALUES (1, ?, ?, ?)"
            " ON CONFLICT(id) DO UPDATE SET host = excluded.host, port = excluded.port,"
            " token = excluded.token",
            (host, int(port), token),
        )
        conn.commit()
    finally:
        conn.close()


def _record_result(text):
    """把本次同步结果记下来，下次打开页面能看到上次同步成不成功。"""
    conn = _raw_conn()
    try:
        conn.execute(
            "UPDATE sync_peer SET last_time = ?, last_result = ? WHERE id = 1",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), text),
        )
        conn.commit()
    finally:
        conn.close()


def get_last_result():
    """读上一次同步结果（页面显示用）。"""
    peer = get_peer()
    if not peer:
        return None
    return {"time": peer.get("last_time"), "text": peer.get("last_result")}


def _http_json(url, payload=None, timeout=15):
    """用标准库发一个 JSON 请求，返回 (ok, dict)，不引入第三方依赖。"""
    try:
        if payload is None:
            req = urllib.request.Request(url)
        else:
            req = urllib.request.Request(
                url, data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, json.loads(resp.read().decode("utf-8"))
    except Exception as exc:          # noqa: BLE001
        return False, {"reason": str(exc)}


_SYNC_LOCK = threading.Lock()      # 同一时刻只允许一次同步，避免两次撞在一起把数据弄乱


def sync_now(user_id=None, manual=False):
    """执行一次双向同步。manual=True 用于「立即同步」按钮（失败要给用户看原因）。"""
    if not _SYNC_LOCK.acquire(blocking=manual):
        # 后台自动同步时如果上一次还没跑完，就直接跳过这次，不排队堆积
        return {"ok": False, "message": "上一次同步还在进行，稍等几秒。"}
    try:
        return _sync_now_locked(user_id)
    finally:
        _SYNC_LOCK.release()


def _sync_now_locked(user_id=None):
    """真正的同步动作（外面已经加了锁）。"""
    peer = get_peer()
    if not peer or not peer.get("host"):
        return {"ok": False, "message": "还没填电脑地址，先在「连接电脑」里填一下。"}

    host, port, token = peer["host"], int(peer["port"] or 5000), peer.get("token") or ""
    base = f"http://{host}:{port}/sync-api"

    if user_id is None:
        row = query_all("SELECT id FROM users WHERE role = 'teacher' ORDER BY id LIMIT 1")
        user_id = row[0]["id"] if row else None

    # 1) 先把本机的改动推给电脑（先推再拉，刚改完的成绩不会被电脑的旧值覆盖掉）
    package = build_package(query_all, source="mobile")
    ok2, data2 = _http_json(f"{base}/push", {"token": token, "package": package})
    if not ok2 or not data2.get("ok"):
        message = "连不上电脑（推送失败）：" + str(data2.get("reason") or "未知原因")
        _record_result(message)
        return {"ok": False, "message": "连不上电脑，检查 WiFi、电脑地址和口令；已保存本机数据未受影响。"}
    pushed = data2.get("result") or {}

    # 2) 再把电脑的数据拉下来，合并进本机（电脑上录的成绩也能到手机上）
    ok, data = _http_json(f"{base}/pull?token={urllib.parse.quote(token)}")
    if ok and data.get("ok"):
        packed = data.get("package") or {}
        pulled = merge_package(packed, user_id, query_all, transaction)
    else:
        message = f"已推送到电脑（新增 {pushed.get('total_new', 0)} / 更新 {pushed.get('total_updated', 0)}），但拉取失败：{data.get('reason')}"
        _record_result(message)
        return {"ok": False, "message": message}

    message = (
        f"同步成功：手机→电脑 新增 {pushed.get('total_new', 0)}、更新 {pushed.get('total_updated', 0)}；"
        f"电脑→手机 新增 {pulled['total_new']}、更新 {pulled['total_updated']}"
    )
    _record_result(message)
    return {"ok": True, "message": message, "pulled": pulled, "pushed": pushed}


def auto_sync_async(user_id):
    """在后台线程静默同步一次（保存成绩后调用，失败不影响页面）。"""
    peer = get_peer()
    if not peer or not peer.get("host"):
        return

    def _run():
        from app import app          # 延迟导入，避免循环 import

        with app.app_context():      # 线程里没有请求上下文，手动建一个
            # 上一次同步还没跑完时等一小会儿再试一次，保证“最后一次改动”一定能同步出去
            for attempt in (1, 2):
                try:
                    result = sync_now(user_id=user_id)
                except Exception:        # noqa: BLE001
                    return               # 自动同步失败就安静跳过，页面上不打扰用户
                if result.get("ok") or "还在进行" not in result.get("message", ""):
                    return
                time.sleep(2)

    threading.Thread(target=_run, daemon=True).start()

#====================================================================
# 文件 40：luopan\sync_merge.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\luopan\sync_merge.py
#====================================================================

# ============================================================
# 【本文件是干什么的】
# 手机版和电脑版各有一份数据库，这个文件负责两件事：
#   1) build_package()：把本机数据打包成一个字典（导出成 json、局域网同步都用它）；
#   2) merge_package()：把另一端送来的包合并进本机数据库。
#
# 【合并规则：改得更多的一方说了算（version 版本号）】
#   每条成绩/评语都带一个 version（这条记录被改过多少次，每次改动 +1）：
#     对方版本 > 本机版本  -> 用对方的覆盖
#     对方版本 < 本机版本  -> 本机更新，跳过
#     版本相同且内容相同   -> 跳过（顺便把版本号对齐，避免两边计数越差越远）
#     版本相同但内容不同   -> 分叉冲突，不覆盖，列出来交人工裁决
#
# 为什么不用 updated_at（修改时间）比大小：手机 SQLite 的时间是 UTC、
# 电脑 MySQL 是本地时间，两者差 8 小时，直接比会判错。版本号跟时区无关，更稳。
# updated_at 仍然放进包里，只用于页面上显示“这条是什么时候改的”。
# 手机端和电脑端都用这一份代码，所以两边规则完全一致。
# ============================================================

from datetime import datetime, timedelta

SYNC_FORMAT = "luopan-sync-v1"   # 数据包格式标记，防止拿错文件
_TIME_FMT = "%Y-%m-%d %H:%M:%S"


def _is_mobile():
    """判断当前跑的是不是手机端（手机端数据库时间存的是 UTC，显示前要 +8）。"""
    try:
        from flask import current_app
        return bool(current_app.config.get("LUOPAN_MOBILE"))
    except Exception:                  # noqa: BLE001
        import os
        return bool(os.getenv("LUOPAN_MOBILE"))


def _to_local(stamp):
    """把数据库里的时间串换算成本地时间（手机端 +8 小时），仅用于显示。"""
    if not stamp:
        return None
    text = str(stamp)[:19]
    try:
        dt = datetime.strptime(text, _TIME_FMT)
    except ValueError:
        return None
    if _is_mobile():
        dt += timedelta(hours=8)
    return dt


def _fmt_score(score, is_absent):
    """把一条成绩显示成人能看的样子：缺考 / 未录 / 88.5 分。"""
    if is_absent:
        return "缺考"
    if score is None:
        return "未录"
    return f"{float(score):.1f} 分"


def name_maps(query_all):
    """批量把 id 翻成名字，避免报告里全是数字。"""
    return {
        "students": {r["id"]: r["real_name"] for r in query_all(
            "SELECT s.id, u.real_name FROM students s JOIN users u ON u.id = s.user_id"
        )},
        "subjects": {r["id"]: r["name"] for r in query_all("SELECT id, name FROM subjects")},
        "exams": {r["id"]: r["name"] for r in query_all("SELECT id, name FROM exams")},
    }


def label_of(maps, exam_id, student_id, subject_id=None):
    """拼出“第二次月考 · 章慧敏 · 数学”这样的可读标签。"""
    parts = []
    if subject_id is not None:
        parts.append(maps["subjects"].get(subject_id, f"科目{subject_id}"))
    parts.append(maps["students"].get(student_id, f"学生{student_id}"))
    parts.append(maps["exams"].get(exam_id, f"考试{exam_id}"))
    return " · ".join(parts)


def build_package(query_all, source="desktop"):
    """把本机的成绩和评语打包成字典（只含成绩与评语，不含账号密码）。"""
    def local_text(stamp):
        dt = _to_local(stamp)
        return dt.strftime(_TIME_FMT) if dt else None

    return {
        "format": SYNC_FORMAT,
        "exported_at": datetime.now().strftime(_TIME_FMT),
        "source": source,
        "scores": [
            {
                "exam_id": r["exam_id"],
                "student_id": r["student_id"],
                "subject_id": r["subject_id"],
                "score": None if r["score"] is None else float(r["score"]),
                "is_absent": int(r["is_absent"]),
                "remark": r["remark"],
                "version": int(r["version"] or 0),
                "updated_at": local_text(r["updated_at"]),   # 只用于显示
            }
            for r in query_all(
                "SELECT exam_id, student_id, subject_id, score, is_absent, remark,"
                " version, updated_at FROM scores"
            )
        ],
        "remarks": [
            {
                "student_id": r["student_id"],
                "exam_id": r["exam_id"],
                "tag": r["tag"],
                "comment": r["comment"],
                "review_status": r["review_status"],
                "version": int(r["version"] or 0),
                # 评语表没有 updated_at，用“创建时间/审批时间”里更晚的那个当作最后修改时间
                "updated_at": local_text(max(filter(None, [r["created_at"], r["reviewed_at"]]),
                                            default=None)),
            }
            for r in query_all(
                "SELECT student_id, exam_id, tag, comment, review_status,"
                " version, created_at, reviewed_at FROM student_remarks"
            )
        ],
    }


def merge_package(payload, operator_id, query_all, transaction):
    """把别人的数据包合并进本机。返回统计信息（不做页面渲染，手机/电脑都能用）。

    参数 operator_id：执行合并的账号 id，写进 updated_by / teacher_id。
    """
    if payload.get("format") != SYNC_FORMAT:
        raise ValueError("数据包格式不对，请用「导出数据包」生成的文件")

    scores = payload.get("scores") or []
    remarks = payload.get("remarks") or []
    maps = name_maps(query_all)
    stats = {
        "scores_new": 0, "scores_updated": 0, "scores_skip": 0, "scores_conflict": 0,
        "remarks_new": 0, "remarks_updated": 0, "remarks_skip": 0, "remarks_conflict": 0,
    }
    changes = []
    conflicts = []

    with transaction() as cursor:
        # ---------------- 成绩 ----------------
        for row in scores:
            exam_id = int(row["exam_id"])
            student_id = int(row["student_id"])
            subject_id = int(row["subject_id"])
            their_version = int(row.get("version") or 0)
            their_score = row.get("score")
            their_absent = 1 if row.get("is_absent") else 0
            their_remark = row.get("remark")
            label = label_of(maps, exam_id, student_id, subject_id)

            cursor.execute(
                "SELECT score, is_absent, remark, version FROM scores"
                " WHERE exam_id = %s AND student_id = %s AND subject_id = %s",
                (exam_id, student_id, subject_id),
            )
            current = cursor.fetchone()
            if current is None:
                cursor.execute(
                    "INSERT INTO scores (exam_id, student_id, subject_id, score, is_absent,"
                    " remark, updated_by, version) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                    (exam_id, student_id, subject_id, their_score, their_absent, their_remark,
                     operator_id, max(their_version, 1)),
                )
                stats["scores_new"] += 1
                changes.append(("新增", label, "（无）", _fmt_score(their_score, their_absent)))
                continue

            my_version = int(current["version"] or 0)
            same = (
                (current["score"] is None and their_score is None)
                or (current["score"] is not None and their_score is not None
                    and abs(float(current["score"]) - float(their_score)) < 1e-9)
            ) and int(current["is_absent"]) == their_absent

            if same:
                stats["scores_skip"] += 1
                # 内容一样但对方计数更大：把版本号追平，避免两边计数越差越远
                if their_version > my_version:
                    cursor.execute(
                        "UPDATE scores SET version = %s WHERE exam_id = %s AND student_id = %s"
                        " AND subject_id = %s",
                        (their_version, exam_id, student_id, subject_id),
                    )
            elif their_version > my_version:
                cursor.execute(
                    "UPDATE scores SET score = %s, is_absent = %s, remark = %s,"
                    " updated_by = %s, version = %s"
                    " WHERE exam_id = %s AND student_id = %s AND subject_id = %s",
                    (their_score, their_absent, their_remark, operator_id,
                     my_version + 1, exam_id, student_id, subject_id),
                )
                stats["scores_updated"] += 1
                changes.append(("覆盖", label,
                                _fmt_score(current["score"], current["is_absent"]),
                                _fmt_score(their_score, their_absent)))
            elif their_version < my_version:
                stats["scores_skip"] += 1
            else:
                stats["scores_conflict"] += 1
                conflicts.append(
                    f"{label}：对面 {_fmt_score(their_score, their_absent)}，"
                    f"本机 {_fmt_score(current['score'], current['is_absent'])}"
                    f"（两边改动次数相同但内容不一样，需要人工确认以哪边为准）"
                )

        # ---------------- 学情评语 ----------------
        for row in remarks:
            student_id = int(row["student_id"])
            exam_id = int(row["exam_id"])
            their_version = int(row.get("version") or 0)
            their_tag = row.get("tag")
            their_comment = row.get("comment")
            their_status = row.get("review_status") or "待审批"
            label = label_of(maps, exam_id, student_id)

            cursor.execute(
                "SELECT tag, comment, review_status, version FROM student_remarks"
                " WHERE student_id = %s AND exam_id = %s",
                (student_id, exam_id),
            )
            current = cursor.fetchone()
            if current is None:
                cursor.execute(
                    "INSERT INTO student_remarks (student_id, exam_id, teacher_id, tag,"
                    " comment, review_status, version) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (student_id, exam_id, operator_id, their_tag, their_comment,
                     their_status, max(their_version, 1)),
                )
                stats["remarks_new"] += 1
                changes.append(("新增", label + " · 评语", "（无）", their_tag or ""))
                continue

            my_version = int(current["version"] or 0)
            same = (current["tag"] == their_tag
                    and (current["comment"] or "") == (their_comment or "")
                    and current["review_status"] == their_status)
            if same:
                stats["remarks_skip"] += 1
                if their_version > my_version:
                    cursor.execute(
                        "UPDATE student_remarks SET version = %s WHERE student_id = %s AND exam_id = %s",
                        (their_version, student_id, exam_id),
                    )
            elif their_version > my_version:
                cursor.execute(
                    "UPDATE student_remarks SET tag = %s, comment = %s, review_status = %s,"
                    " teacher_id = %s, version = %s WHERE student_id = %s AND exam_id = %s",
                    (their_tag, their_comment, their_status, operator_id,
                     my_version + 1, student_id, exam_id),
                )
                stats["remarks_updated"] += 1
                changes.append(("覆盖", label + " · 评语", current["tag"] or "", their_tag or ""))
            elif their_version < my_version:
                stats["remarks_skip"] += 1
            else:
                stats["remarks_conflict"] += 1
                conflicts.append(f"{label} · 评语：两边修改次数相同但内容不同，需要人工确认")

    total_new = stats["scores_new"] + stats["remarks_new"]
    total_updated = stats["scores_updated"] + stats["remarks_updated"]
    total_skip = stats["scores_skip"] + stats["remarks_skip"]
    total_conflict = stats["scores_conflict"] + stats["remarks_conflict"]
    return {
        "exported_at": payload.get("exported_at"),
        "source": payload.get("source"),
        "stats": stats,
        "total_new": total_new,
        "total_updated": total_updated,
        "total_skip": total_skip,
        "total_conflict": total_conflict,
        "changes": changes,
        "conflicts": conflicts,
    }

#====================================================================
# 文件 41：mobile_server.py
# 位置：学情罗盘-离线注释版\mobile\android\app\src\main\python\mobile_server.py
#====================================================================

# -*- coding: utf-8 -*-
"""Android 离线版启动器：在手机本地拉起 Flask（127.0.0.1:5001），WebView 再访问自己。

注意：这个文件只在 APK 里用；桌面/U 盘版仍然走 run.py + MySQL，两者互不影响。
"""

import os
import sys
import traceback

PORT = 5001


def _log(data_dir, text):
    """把启动过程一步步写进日志，出问题时能看出卡在哪一环。"""
    try:
        with open(os.path.join(data_dir, "mobile_error.log"), "a", encoding="utf-8") as handle:
            handle.write(text + "\n")
    except Exception:
        pass


def _migrate_db(data_dir):
    """老版本 APK 装过之后，私有目录里那份 luopan.db 是旧的（没有 version 列）。
    这里做一次就地升级，免得老用户升级后打开就报 "no such column: version"。"""
    import sqlite3

    path = os.path.join(data_dir, "luopan.db")
    if not os.path.exists(path):
        return "跳过（还没有数据库文件）"
    conn = sqlite3.connect(path)
    added = []
    try:
        for table in ("scores", "student_remarks"):
            cols = {row[1] for row in conn.execute("PRAGMA table_info(%s)" % table)}
            if not cols:
                continue
            if "version" not in cols:
                conn.execute("ALTER TABLE %s ADD COLUMN version INTEGER NOT NULL DEFAULT 1" % table)
                added.append(table)
        conn.commit()
    finally:
        conn.close()
    return ("已补 version 列：" + ",".join(added)) if added else "数据库已是最新"


def start(data_dir):
    """由 MainActivity 在后台线程调用；data_dir 是应用私有可写目录。"""
    try:
        _log(data_dir, "1) Python 已启动, data_dir=" + data_dir)

        # 1. 告诉整套代码：可写目录在哪（数据库、配置文件、上传目录都落在这里）
        os.environ["LUOPAN_DATA_DIR"] = data_dir
        _log(data_dir, "1.5) " + _migrate_db(data_dir))

        # 2. Flask 源码在 python/luopan 下，blueprints 用的是扁平 import，所以要把它加进 sys.path
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "luopan")
        if base not in sys.path:
            sys.path.insert(0, base)
        _log(data_dir, "2) 源码目录=%s 存在=%s" % (base, os.path.isdir(base)))

        # 3. 模板和静态文件是相对当前工作目录找的，切到 luopan 目录最稳妥
        os.chdir(base)

        _log(data_dir, "3) 开始 import app ...")
        from app import app            # noqa: E402  导入后即完成建库、蓝图注册等
        app.config["LUOPAN_MOBILE"] = True   # 让“导出数据包”知道自己是手机端
        _log(data_dir, "4) import 成功, 准备监听 127.0.0.1:%s" % PORT)

        # 4. 只监听本机回环，手机外部访问不到，安全；WebView 通过 127.0.0.1 访问
        app.run(host="127.0.0.1", port=PORT, debug=False, use_reloader=False, threaded=True)
    except BaseException:
        _log(data_dir, "!! 启动失败:\n" + traceback.format_exc())
        raise

