"""Build static Vercel pages from existing UI source, without importing the app or .env.

Only Python's standard library is used. No database, mail, AI, or auth calls run.
"""
import ast
import json
import os
from pathlib import Path
import re
import shutil
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / 'api' / 'templates'
STATIC = ROOT / 'api' / 'static'
DEFAULT_BACKEND = 'https://property-search-hub.onrender.com'
PROPERTY_MARKER = '__APNAGHAR_PROPERTY_ID__'

PUBLIC_PAGES = {
    '/': 'landing.html', '/login': 'login.html', '/chat': 'chat.html',
    '/properties/browse': 'browse.html', '/saved': 'saved.html',
    '/my-properties': 'my_properties.html', '/broker/login': 'broker_login.html',
    '/broker/apply': 'broker_apply.html', '/admin/login': 'admin_login.html',
}
BROKER_PAGES = {
    '/broker': 'broker_dashboard', '/broker/pipeline': 'broker_pipeline_page',
    '/broker/meetings': 'broker_meetings_page', '/broker/add': 'broker_add_page',
    '/broker/upload': 'broker_upload_page', '/broker/listings': 'broker_listings_page',
    '/broker/analytics/visual': 'broker_analytics_visual',
    '/broker/edit/:id': 'broker_edit_page', '/broker/images/:id': 'broker_image_manager',
    '/broker/properties/:id/complete': 'broker_completion_page',
}
ADMIN_PAGES = {
    '/admin': ('admin_home.html', 'overview', 'Overview', 'home.js'),
    '/admin/properties': ('admin_properties.html', 'properties', 'Properties', 'properties.js'),
    '/admin/brokers/manage': ('admin_brokers.html', 'brokers', 'Brokers', 'brokers.js'),
}
ASSETS = {
    'shared.css': TEMPLATES / 'shared.css',
    'customer-nav.js': STATIC / 'customer_nav.js',
    'email-login.js': STATIC / 'email_login.js',
    'saved-store.js': STATIC / 'saved_store.js', 'saved.js': STATIC / 'saved.js',
    'my-properties.js': STATIC / 'my_properties.js',
    'admin/styles.css': STATIC / 'admin.css', 'admin/common.js': STATIC / 'admin_common.js',
    'admin/home.js': STATIC / 'admin_dashboard.js', 'admin/properties.js': STATIC / 'admin_properties.js',
    'admin/brokers.js': STATIC / 'admin_brokers.js',
}


def source(path):
    return path.read_text(encoding='utf-8')


def literal(node, values):
    """Read UI literals only; never evaluate Python or import server modules."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name) and node.id in values:
        return values[node.id]
    if isinstance(node, ast.JoinedStr):
        return ''.join(literal(item.value, values) if isinstance(item, ast.FormattedValue)
                       else literal(item, values) for item in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return literal(node.left, values) + literal(node.right, values)
    raise ValueError('Unsupported UI expression; update the frontend exporter: ' + ast.dump(node)[:140])


def broker_html(function):
    if function.name == 'broker_add_page':
        values = {'content': source(TEMPLATES / 'broker_add.html'),
                  'scripts': '<script>' + source(STATIC / 'broker_add.js') + '</script>'}
    elif function.name == 'broker_completion_page':
        values = {'content': source(TEMPLATES / 'broker_completion.html'), 'scripts': ''}
    else:
        values = {'pid': PROPERTY_MARKER}
        if function.name == 'broker_pipeline_page':
            stages_node = next(item.value for item in function.body if isinstance(item, ast.Assign)
                               and isinstance(item.targets[0], ast.Name) and item.targets[0].id == 'stages')
            columns_node = next(item.value.args[0].elt for item in function.body if isinstance(item, ast.Assign)
                                and isinstance(item.targets[0], ast.Name) and item.targets[0].id == 'cols')
            values['cols'] = ''.join(literal(columns_node, {'s': stage, 'lbl': label, 'c': color})
                                    for stage, label, color in ast.literal_eval(stages_node))
        for statement in function.body:
            if isinstance(statement, ast.Assign) and isinstance(statement.targets[0], ast.Name):
                name = statement.targets[0].id
                if name in {'content', 'scripts'}:
                    values[name] = literal(statement.value, values)
    render = next(item for item in ast.walk(function) if isinstance(item, ast.Call)
                  and isinstance(item.func, ast.Name) and item.func.id == '_broker_page')
    kwargs = {item.arg: literal(item.value, values) for item in render.keywords}
    page = source(TEMPLATES / 'broker_base.html')
    for flag in ('DASH', 'PIPE', 'ANAL', 'MEET', 'LIST', 'ADD', 'UPL'):
        page = page.replace('{{A_' + flag + '}}', 'active' if kwargs.get('active') == flag else '')
    page = (page.replace('{{TITLE}}', literal(render.args[0], values))
            .replace('{{CONTENT}}', values['content']).replace('{{HDR_EXTRA}}', kwargs.get('hdr_extra', ''))
            .replace('{{SCRIPTS}}', kwargs.get('scripts', values.get('scripts', ''))))
    # Dynamic property IDs come from the URL, never build-time customer data.
    return page.replace("const PID='" + PROPERTY_MARKER + "';", 'const PID=window.ApnaGharFrontend.propertyId;')


def admin_html(template, active, title, script):
    page = (source(TEMPLATES / 'admin_base.html').replace('{{TITLE}}', title)
            .replace('{{CONTENT}}', source(TEMPLATES / template))
            .replace('{{PAGE_SCRIPT}}', '/static/admin/' + script))
    for name in ('overview', 'properties', 'brokers'):
        page = page.replace('{{' + name.upper() + '_ACTIVE}}', 'active' if name == active else '')
        page = page.replace('{{' + name.upper() + '_CURRENT}}', 'aria-current="page"' if name == active else '')
    return page


def backend_origin(value):
    parsed = urlparse(value)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.path not in ('', '/')):
        raise ValueError('BACKEND_ORIGIN must be an HTTPS origin without credentials, paths or query strings.')
    return value.rstrip('/')


def build(output=None, backend=None):
    output = Path(output) if output else ROOT / 'frontend' / '.vercel' / 'output'
    # Only this fixed build output directory can ever be replaced.
    output = output.resolve()
    expected = (ROOT / 'frontend' / '.vercel' / 'output').resolve()
    if output != expected:
        raise ValueError('Build output must be frontend/.vercel/output')
    if output.exists():
        shutil.rmtree(output)
    static = output / 'static'
    static.mkdir(parents=True)
    backend = backend_origin(backend or os.environ.get('BACKEND_ORIGIN', DEFAULT_BACKEND))
    functions = {node.name: node for node in ast.parse(source(ROOT / 'api' / 'main.py')).body
                 if isinstance(node, ast.AsyncFunctionDef)}
    pages = {path: source(TEMPLATES / template) for path, template in PUBLIC_PAGES.items()}
    pages.update({path: broker_html(functions[name]) for path, name in BROKER_PAGES.items()})
    pages.update({path: admin_html(*args) for path, args in ADMIN_PAGES.items()})
    routes = [
        {'src': r'/backend/(.*)', 'dest': backend + '/$1',
         'headers': {'Cache-Control': 'private, no-store'}},
        {'handle': 'filesystem'},
    ]
    for index, (path, page) in enumerate(pages.items()):
        # This script must precede the page's own scripts and fetch wrappers.
        page = page.replace('<head>', '<head><script src="/static/api-proxy.js"></script>', 1)
        if path.startswith(('/admin', '/broker')):
            page = page.replace('</head>', '<meta name="robots" content="noindex,nofollow"></head>', 1)
        if '{{' in page:
            raise ValueError('Unresolved template expression in ' + path)
        filename = 'pages/page-' + str(index) + '.html'
        target = static / filename
        target.parent.mkdir(exist_ok=True)
        target.write_text(page, encoding='utf-8')
        pattern = re.escape(path).replace(':id', r'[A-Za-z0-9_-]{1,200}')
        routes.append({'src': pattern + ('?$' if path == '/' else '/?$'), 'dest': '/' + filename})
    for target_name, original in ASSETS.items():
        target = static / 'static' / target_name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(original.read_bytes())
    shutil.copyfile(ROOT / 'frontend' / 'api-proxy.js', static / 'static' / 'api-proxy.js')
    (static / '404.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Page not found — ApnaGhar</title><h1>Page not found</h1><a href="/">Back to ApnaGhar</a></html>', encoding='utf-8')
    routes.append({'src': '/.*', 'status': 404, 'dest': '/404.html'})
    (output / 'config.json').write_text(json.dumps({'version': 3, 'routes': routes}, indent=2), encoding='utf-8')
    print(f'Built {len(pages)} static pages. API requests proxy to {backend}. No app imports or credentials used.')
    return output


if __name__ == '__main__':
    build()
