"""Option 3: local active/cancelled predio reference, read without modifying the file."""
from openpyxl import load_workbook
from .readers import normalized,NPN_NAMES

REQUIRED={'municipio_codigo','estado'}


def inspect_estado_predios(filename,sheet=None):
    book=load_workbook(filename,read_only=True,data_only=True)
    try:
        names=book.sheetnames;selected=sheet or next((s for s in names if normalized(s)=='estadopredio'),names[0])
        worksheet=book[selected];worksheet.reset_dimensions()
        for number,row in enumerate(worksheet.iter_rows(max_row=50,values_only=True),1):
            headers=[str(value or '') for value in row];keys=[normalized(value) for value in headers]
            npn=next((keys.index(name) for name in NPN_NAMES if name in keys),None)
            if npn is not None and REQUIRED.issubset(keys):return names,selected,number,headers,npn,keys.index('municipio_codigo'),keys.index('estado')
        raise ValueError('La opción 3 requiere MUNICIPIO_CODIGO, NUMERO_PREDIAL y ESTADO en la misma hoja.')
    finally:book.close()


def municipality_code(value):
    if isinstance(value,float) and value.is_integer():value=int(value)
    value=str(value or '').strip()
    return value.zfill(5) if value.isascii() and value.isdigit() and len(value)<=5 else ''


def estado_records(filename,sheet,header,column,municipality_column,state_column,municipality,stats):
    for key in ('read','other_municipalities','unknown_state','invalid_municipality','municipality_mismatch','active_rows','cancelled_rows'):stats[key]=0
    book=load_workbook(filename,read_only=True,data_only=True)
    try:
        worksheet=book[sheet];worksheet.reset_dimensions()
        for number,row in enumerate(worksheet.iter_rows(min_row=header+1,max_col=max(column,municipality_column,state_column)+1,values_only=True),header+1):
            if all(value is None or value=='' for value in row):continue
            stats['read']+=1;code=municipality_code(row[municipality_column])
            if not code:stats['invalid_municipality']+=1;continue
            if code!=municipality:stats['other_municipalities']+=1;continue
            raw=row[column]
            if isinstance(raw,str) and len(raw.strip())==30 and raw.strip()[:5]!=code:
                stats['municipality_mismatch']+=1;continue
            state=str(row[state_column] or '').strip().upper()
            if state not in ('ACTIVO','CANCELADO'):stats['unknown_state']+=1;continue
            stats['active_rows' if state=='ACTIVO' else 'cancelled_rows']+=1
            yield number,raw
    finally:book.close()
