"""Funções compartilhadas: HTTP com novas tentativas, datas e leitura/gravação de JSON."""
import json, os, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "data")
BRT = timezone(timedelta(hours=-3))
UA = "Mozilla/5.0 (compatible; painel-economia-brasil/1.0)"


def agora():
    return datetime.now(BRT)


def baixar(url, corpo=None, tentativas=3, espera=60, codificacao="utf-8"):
    """Baixa uma URL (POST em JSON quando há corpo) e devolve o texto."""
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cab = {"User-Agent": UA, "Accept": "application/json, text/html;q=0.9, */*;q=0.5"}
    if dados:
        cab["Content-Type"] = "application/json"
    erro = None
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, data=dados, headers=cab)
            with urllib.request.urlopen(req, timeout=espera) as r:
                return r.read().decode(codificacao, "replace")
        except urllib.error.HTTPError as e:
            erro = e
            if e.code in (400, 401, 404) or (e.code == 403 and "ibge.gov.br" not in url):  # o IBGE usa 403 para excesso de pedidos
                break
        except Exception as e:  # rede instável: tenta de novo
            erro = e
        time.sleep(3 * (i + 1) ** 2)
    raise RuntimeError(f"{erro}")


def baixar_json(url, corpo=None, **kw):
    for i in range(3):  # às vezes a fonte responde 200 com uma página de erro
        try:
            return json.loads(baixar(url, corpo, **kw))
        except json.JSONDecodeError:
            if i == 2:
                raise RuntimeError("a fonte respondeu algo que não é JSON") from None
            time.sleep(4 * (i + 1))


def ler(nome, padrao=None):
    try:
        with open(os.path.join(DADOS, nome), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return padrao


def gravar(nome, obj):
    os.makedirs(DADOS, exist_ok=True)
    destino = os.path.join(DADOS, nome)
    with open(destino + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(destino + ".tmp", destino)


def numero(v):
    """Converte valor da fonte em número; símbolos de dado ausente ('-', '...', 'X') viram None."""
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None
