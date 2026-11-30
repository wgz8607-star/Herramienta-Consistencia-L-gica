"""Read an already-installed validator configuration without executing its code."""
import ast,importlib.util
from pathlib import Path


def installed_password(expected):
    try:
        spec=importlib.util.find_spec('qgis_control_calidad')
        if spec is None or not spec.origin:return None
        tree=ast.parse((Path(spec.origin).parent/'dialog.py').read_text(encoding='utf-8'))
        values={}
        class Resolve(ast.NodeTransformer):
            def visit_Name(self,node):
                return ast.Constant(value=values[node.id]) if node.id in values else node
        for statement in tree.body:
            if isinstance(statement,ast.Assign) and len(statement.targets)==1 and isinstance(statement.targets[0],ast.Name):
                name=statement.targets[0].id
                if name in ('POSTGRES_HOST','REPOSITORY_CONNECTION'):values[name]=ast.literal_eval(Resolve().visit(statement.value))
        params=values.get('REPOSITORY_CONNECTION',{})
        if all(params.get(key)==expected.get(key) for key in ('host','port','dbname','user')):return params.get('password')
    except (OSError,ValueError,SyntaxError,ImportError,TypeError):return None
    return None
