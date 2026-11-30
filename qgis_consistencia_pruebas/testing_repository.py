"""Read-only catalog for test execution, independent of publication/active flags."""
from collections import defaultdict
from contextlib import closing
import psycopg2
from psycopg2 import sql

RULE_COLUMNS={'componente','codigo_regla','tipo','sentencia_sql'}


def discover_sources(params,model,snc=False):
    schemas=('sql_cica','sql_cica_prueba') if model=='CICA' else ('sql_modelo_interno','sql_modelo_interno_prueba')
    with closing(psycopg2.connect(**params,connect_timeout=8)) as connection:
        connection.set_session(readonly=True)
        with connection,connection.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout='20s'")
            cursor.execute("SELECT table_schema,table_name,column_name FROM information_schema.columns WHERE ((table_schema='public' AND table_name LIKE 'reglas_%%') OR table_schema=ANY(%s)) AND has_table_privilege(current_user,quote_ident(table_schema)||'.'||quote_ident(table_name),'SELECT') ORDER BY table_schema,table_name,ordinal_position",(list(schemas),))
            found=defaultdict(set)
            for schema,table,column in cursor.fetchall():found[(schema,table)].add(column)
    sources=[]
    for (schema,table),columns in sorted(found.items()):
        if schema!='public' or not (RULE_COLUMNS|{'version'}).issubset(columns):continue
        name=table.casefold();is_snc='cargue_snc' in name
        if is_snc!=snc:continue
        is_cica='cica' in name;is_internal=any(word in name for word in ('interno','xtf','modelo_interno'))
        if (model=='CICA' and is_internal) or (model!='CICA' and is_cica):continue
        sources.append({'kind':'tables','schema':schema,'tables':[table],'columns':sorted(columns),'label':schema+'.'+table,'snc':snc})
    if not snc:
        for schema in schemas:
            rules=found.get((schema,'reglas'),set());versions=found.get((schema,'versiones'),set())
            if (RULE_COLUMNS|{'version_id'}).issubset(rules) and {'id','codigo'}.issubset(versions):
                sources.append({'kind':'schema','schema':schema,'columns':sorted(rules),'version_columns':sorted(versions),'label':schema+'.reglas','snc':False})
    return {'kind':'catalog','sources':sources,'label':'Repositorios de pruebas · '+model,'snc':snc}


def _expression(columns,name,cast='text',fallback="''"):
    return sql.SQL('{}::'+cast).format(sql.Identifier(name)) if name in columns else sql.SQL(fallback)


def list_all_versions(params,catalog):
    output=[]
    with closing(psycopg2.connect(**params,connect_timeout=8)) as connection:
        connection.set_session(readonly=True)
        with connection,connection.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout='20s'")
            for source in catalog['sources']:
                columns=set(source['columns'])
                active=sql.Identifier('activa') if 'activa' in columns else sql.SQL('TRUE')
                if source['kind']=='tables':
                    table=source['tables'][0]
                    marked=sql.Identifier('version_publicada') if 'version_publicada' in columns else sql.SQL('NULL::boolean')
                    cursor.execute(sql.SQL("SELECT version,COALESCE(max({description}),''),bool_and({marked} IS TRUE),bool_or({marked} IS TRUE),max({date}),count(*) FILTER (WHERE {active} IS TRUE),count(*) FILTER (WHERE {active} IS NOT TRUE) FROM {schema}.{table} GROUP BY version ORDER BY max({date}) DESC NULLS LAST,version DESC NULLS LAST").format(
                        description=_expression(columns,'descripcion_version'),marked=marked,date=_expression(columns,'fecha_actualizacion','timestamptz','NULL::timestamptz'),active=active,schema=sql.Identifier(source['schema']),table=sql.Identifier(table)))
                    for version,description,all_marked,any_marked,date,enabled,disabled in cursor.fetchall():
                        publication=('Sin marca de publicación' if 'version_publicada' not in columns else 'Publicada' if all_marked else 'Marca mixta' if any_marked else 'No marcada')
                        output.append({'id':{'table':table,'version':version},'codigo':str(version) if version is not None else '(Sin versión)','description':description,'state':publication,'date':date,'active':enabled,'inactive':disabled,'source':source})
                else:
                    vc=set(source['version_columns'])
                    cursor.execute(sql.SQL("SELECT v.id,v.codigo,COALESCE({description},''),COALESCE({state},'Sin estado'),{date},count(r.codigo_regla) FILTER (WHERE {active} IS TRUE),count(r.codigo_regla) FILTER (WHERE {active} IS NOT TRUE) FROM {schema}.versiones v LEFT JOIN {schema}.reglas r ON r.version_id=v.id GROUP BY v.id,v.codigo,{description},{state},{date} ORDER BY {date} DESC NULLS LAST,v.codigo DESC").format(
                        description=sql.SQL('v.{}::text').format(sql.Identifier('descripcion')) if 'descripcion' in vc else sql.SQL("''::text"),state=sql.SQL('v.{}::text').format(sql.Identifier('estado')) if 'estado' in vc else sql.SQL("'Sin estado'::text"),date=sql.SQL('v.{}').format(sql.Identifier('fecha_publicacion')) if 'fecha_publicacion' in vc else sql.SQL('NULL::timestamptz'),active=sql.SQL('r.{}').format(active) if 'activa' in columns else sql.SQL('TRUE'),schema=sql.Identifier(source['schema'])))
                    for version,code,description,state,date,enabled,disabled in cursor.fetchall():
                        output.append({'id':version,'codigo':str(code),'description':description,'state':state,'date':date,'active':enabled,'inactive':disabled,'source':source})
    return output


def load_version_rules(params,version,include_inactive=True,snc_category='Cargue SNC'):
    source=version['source'];columns=set(source['columns']);description='descripcion_regla' if source['kind']=='tables' else 'descripcion'
    with closing(psycopg2.connect(**params,connect_timeout=8)) as connection:
        connection.set_session(readonly=True)
        with connection,connection.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout='20s'")
            table=version['id']['table'] if source['kind']=='tables' else 'reglas'
            if source['kind']=='tables' and table not in source['tables']:raise ValueError('Tabla ajena al repositorio seleccionado.')
            field='version' if source['kind']=='tables' else 'version_id'
            value=version['id']['version'] if source['kind']=='tables' else version['id']
            query=sql.SQL("SELECT componente,codigo_regla,tipo,sentencia_sql,COALESCE({description},''),{active} FROM {schema}.{table} WHERE {field} IS NOT DISTINCT FROM %s").format(description=_expression(columns,description),active=sql.Identifier('activa') if 'activa' in columns else sql.SQL('TRUE'),schema=sql.Identifier(source['schema']),table=sql.Identifier(table),field=sql.Identifier(field))
            if not include_inactive and 'activa' in columns:query+=sql.SQL(' AND activa IS TRUE')
            query+=sql.SQL(' ORDER BY componente,')+(sql.SQL('orden NULLS LAST,') if 'orden' in columns else sql.SQL(''))+sql.SQL('codigo_regla')
            cursor.execute(query,(value,))
            return [{'component':snc_category if source.get('snc') and str(row[2]).upper()=='CONTROL' else row[0], 'source_component':row[0],'rule':row[1],'type':str(row[2]).strip().upper(),'sql':row[3],'description':row[4],'active':bool(row[5])} for row in cursor.fetchall()]
