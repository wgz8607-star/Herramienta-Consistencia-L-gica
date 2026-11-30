"""Local access gate for the test tool; the key is never stored as plaintext."""
import hashlib,hmac
from qgis.PyQt.QtWidgets import QInputDialog,QLineEdit,QMessageBox

SALT=bytes.fromhex('d537a190b7b94793bbab19827c4518e3')
EXPECTED='020a24a394ae239918fe38b4e5ed339f7a31e8749fa1f3f1114ea03abffdc376'


def valid_key(value):
    candidate=hashlib.pbkdf2_hmac('sha256',value.encode('utf-8'),SALT,240000).hex()
    return hmac.compare_digest(candidate,EXPECTED)


def authorize(parent=None):
    value,accepted=QInputDialog.getText(parent,'Acceso · Consistencia Lógica PRUEBAS','Clave de la herramienta de pruebas:',QLineEdit.Password)
    if not accepted:return False
    if valid_key(value):return True
    QMessageBox.warning(parent,'Acceso no autorizado','La clave no es correcta. No se habilitó la herramienta de pruebas.')
    return False
