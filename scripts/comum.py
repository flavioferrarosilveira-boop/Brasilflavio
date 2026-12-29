"""Funções compartilhadas: HTTP com novas tentativas, datas e leitura/gravação de JSON."""
import json, os, ssl, threading, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "data")
BRT = timezone(timedelta(hours=-3))
UA = "Mozilla/5.0 (compatible; painel-economia-brasil/1.0)"


def agora():
    return datetime.now(BRT)


QUEDAS = {}  # falhas seguidas por servidor nesta coleta
LIMITE_QUEDAS = 3


def baixar(url, corpo=None, tentativas=3, espera=60, codificacao="utf-8", certificado=None, cabecalhos=None):
    """Baixa uma URL (POST quando há corpo: bytes vão como formulário, o resto como JSON) e devolve o texto.
    `certificado`: intermediário que o site esquece de enviar; a verificação até a raiz continua valendo."""
    seguro = None
    if certificado:
        seguro = ssl.create_default_context()
        seguro.load_verify_locations(os.path.join(os.path.dirname(__file__), "certificados", certificado))
    dados = corpo if isinstance(corpo, bytes) or corpo is None else json.dumps(corpo).encode()
    cab = {"User-Agent": UA, "Accept": "application/json, text/html;q=0.9, */*;q=0.5"} | (cabecalhos or {})
    if dados:
        cab["Content-Type"] = "application/x-www-form-urlencoded" if isinstance(corpo, bytes) else "application/json"
    erro, servidor, fora = None, url.split("/")[2], True
    if QUEDAS.get(servidor, 0) >= LIMITE_QUEDAS:
        raise RuntimeError(f"{servidor} está fora do ar; ficam os dados anteriores")
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, data=dados, headers=cab)
            with urllib.request.urlopen(req, timeout=espera, context=seguro) as r:
                texto = r.read().decode(codificacao, "replace")
            QUEDAS[servidor] = 0
            return texto
        except urllib.error.HTTPError as e:
            erro = e
            if e.code in (400, 401, 404) or (e.code == 403 and "ibge.gov.br" not in url):  # o IBGE usa 403 para excesso de pedidos
                fora = False  # o servidor respondeu: o problema é só este pedido
                break
        except Exception as e:  # rede instável: tenta de novo
            erro = e
        if i < tentativas - 1:
            time.sleep(3 * (i + 1) ** 2)
    if fora:
        QUEDAS[servidor] = QUEDAS.get(servidor, 0) + 1
    raise RuntimeError(f"{erro}")


def baixar_json(url, corpo=None, **kw):
    for i in range(3):  # às vezes a fonte responde 200 com uma página de erro
        try:
            return json.loads(baixar(url, corpo, **kw))
        except json.JSONDecodeError:
            if i == 2:
                raise RuntimeError("a fonte respondeu algo que não é JSON") from None
            time.sleep(4 * (i + 1))


def com_prazo(fn, chaves, segundos):
    """Roda fn(chave) em paralelo e devolve só o que terminou no prazo: uma fonte lenta não segura o painel."""
    prontos = {}
    fios = [threading.Thread(target=lambda k=k: prontos.__setitem__(k, fn(k)), daemon=True) for k in chaves]
    for f in fios:
        f.start()
    fim = time.monotonic() + segundos
    for f in fios:
        f.join(max(0, fim - time.monotonic()))
    return dict(prontos)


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


FMI_URL = "https://www.imf.org/external/datamapper/api/v1/"
_fmi, _vez_fmi = {}, threading.Lock()


def fmi(codigo):
    """{país: {ano: valor}} de um indicador do FMI. O arquivo vem com todos os países: baixa uma vez só por coleta."""
    with _vez_fmi:
        if codigo not in _fmi:
            _fmi[codigo] = baixar_json(FMI_URL + codigo)["values"][codigo]
        return _fmi[codigo]
