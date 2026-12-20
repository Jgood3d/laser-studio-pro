"""Journal des échanges avec le graveur, sans données personnelles : il se copie pour demander de l'aide.

Masqués : mot de passe et nom du réseau Wi-Fi (les cartes ESP32, Longer Ray5, Grbl_ESP32, ESP3D… les donnent en clair
dans « $I » et les reçoivent dans leurs commandes), adresses IP et MAC, nom de l'utilisateur dans les chemins.
exchange_logger() rend un journal qui les masque avant tout enregistrement, quelle que soit la sortie (mémoire,
fichier, console), traces d'erreur comprises ; hide_in_record s'ajoute aussi à une sortie qui reçoit d'autres journaux.
Ce qui part au graveur, l'analyse de ses réponses, les chemins utilisés et l'interface ne passent pas par ici."""
import ipaddress
import logging
import os
import re

MASK = "********"           # toujours la même longueur : elle ne dit rien de celle de la valeur

# Un mot de passe ou un nom de réseau peut contenir « : », « ] » ou des espaces : il va jusqu'à un champ connu de la
# même ligne, au « ] » final ou au bout de la ligne. Dans le doute, trop de texte est masqué plutôt que pas assez.
_VALUE_END = (r'(?=:(?:Mode|[A-Z_/]*SS(?:ID|DI)|IP|MAC|RSSI|Signal|Channel|Status|[A-Z_/]*Password)=|\s»\s:'
              r'|"?\]?\s*$)')
_WIFI_RE = re.compile(
    r'((?:password|passwd|passphrase|ss(?:id|di))"?\s*[=:]\s*"?'
    # Mots plus courants : « : » seulement après un guillemet (JSON), sinon « {key: … } » d'une trace serait masqué.
    r'|(?<![a-z])(?:pwd|pass|psk|key)(?:"\s*:|\s*=)\s*"?'
    # ESP3D : réseau rejoint (100, 101), point d'accès (105, 106), mots de passe des comptes (550, 551).
    r'|[\[$]ESP(?:10[0156]|55[01])(?:\]|=)'
    r'|\[MSG:Connecting (?:to )?)'                     # Grbl_ESP32 : « [MSG:Connecting réseau] »
    r'.*?' + _VALUE_END, re.IGNORECASE | re.MULTILINE)
_ACCESS_POINT_RE = re.compile(r'(\[MSG:Local access point ).*(?= started)', re.IGNORECASE)
# Pas d'autre chiffre ni groupe collé : une empreinte de certificat ou une version ne sont pas des adresses.
_MAC_RE = re.compile(r'(?<![\w:-])[0-9a-f]{2}([:-])[0-9a-f]{2}(?:\1[0-9a-f]{2}){4}(?!\w|[:-][0-9a-f]{2}(?!\w))'
                     r'|(?<=MAC[=:])[0-9a-f]{12}(?!\w)', re.IGNORECASE)
_IP_RE = re.compile(r'(?<![\w.-])(?<!version )(?:\d{1,3}\.){3}\d{1,3}(?!\w|\.\d)'
                    r'|(?<![\w:.])(?=[0-9a-f:]*[0-9a-f]{3}:)[0-9a-f]{0,4}(?::[0-9a-f]{0,4}){2,7}(?![\w:])',
                    re.IGNORECASE)
# Nom d'utilisateur d'un chemin, « \\ » doublés (repr) compris ; il peut contenir des espaces et une apostrophe.
_USER_RE = re.compile(r'''([\\/]+(?:home|users)[\\/]+)'''
                      r'''(?:[^\\/:*?"<>|\r\n]+(?=[\\/])|[^\\/:*?"'<>|\r\n]+)''', re.IGNORECASE)


def _hide_ip(match):
    """Les adresses de la machine elle-même (127.0.0.1, ::1, 0.0.0.0) ne disent rien de l'utilisateur."""
    try:
        address = ipaddress.ip_address(match.group())
    except ValueError:                  # heure « 11:05:48 », version « 10.0.26300.1 »…
        return match.group()
    return match.group() if address.is_loopback or address.is_unspecified else MASK


def hide_private_data(value):
    """`value` sans données personnelles (MASK à leur place) ; listes, tuples et dictionnaires sont parcourus, une
    exception ou un chemin devient son texte, le reste (nombres, None…) est rendu tel quel."""
    if isinstance(value, (BaseException, os.PathLike)):
        value = str(value)
    if isinstance(value, str):
        value = _WIFI_RE.sub(lambda match: match.group(1) + MASK, value)
        value = _ACCESS_POINT_RE.sub(lambda match: match.group(1) + MASK, value)
        value = _IP_RE.sub(_hide_ip, _MAC_RE.sub(MASK, value))
        return _USER_RE.sub(lambda match: match.group(1) + MASK, value)
    if isinstance(value, list):
        return [hide_private_data(item) for item in value]
    if isinstance(value, tuple):
        return tuple(hide_private_data(item) for item in value)
    if isinstance(value, dict):
        return {key: hide_private_data(item) for key, item in value.items()}
    return value


def hide_in_record(record):
    """Filtre de journal : masque le message, ses valeurs et la trace d'erreur ; garde tous les messages."""
    record.msg, record.args = hide_private_data(record.msg), hide_private_data(record.args)
    if record.exc_info and not record.exc_text:
        # Texte de la trace préparé ici : les sorties reprennent exc_text tel quel au lieu de le refaire.
        record.exc_text = logging.Formatter().formatException(record.exc_info)
    record.exc_text = hide_private_data(record.exc_text)
    record.stack_info = hide_private_data(record.stack_info)
    return True


def exchange_logger(name):
    """Journal `name`, données personnelles masquées. Chaque module qui écrit des lignes du graveur ou des chemins
    l'obtient ici (un filtre ne s'applique pas aux journaux enfants)."""
    logger = logging.getLogger(name)
    logger.addFilter(hide_in_record)       # sans effet s'il y est déjà
    return logger
