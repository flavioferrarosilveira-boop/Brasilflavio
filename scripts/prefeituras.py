"""Gasto das prefeituras com segurança, nas cidades com mais de 100 mil habitantes.
Fonte: contas anuais (DCA, Anexo I-E) que cada prefeitura envia ao Tesouro Nacional (Siconfi)."""
import time
from comum import agora, baixar_json, gravar, ler

API = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio={}&no_anexo=DCA-Anexo%20I-E&id_ente={}"
PRIMEIRO = 2021
POR_DIA = 60  # o Tesouro pede no máximo um pedido por segundo
BRASILIA = "5300108"  # o Distrito Federal já está na conta dos estados


def ler_dca(itens):
    """[segurança, despesa total, policiamento, defesa civil] em R$ milhões, valores liquidados; None se a prefeitura não enviou."""
    v = {}
    for i in itens:
        if i["coluna"] != "Despesas Liquidadas":
            continue
        if i["conta"].startswith("Despesas Intra"):  # pagamentos entre órgãos da própria prefeitura ficam fora
            break
        v.setdefault(i["conta"].split(" - ")[0], i["valor"] or 0)
    total = v.get("Despesas Exceto Intraorçamentárias")
    return [round(x / 1e6, 2) for x in (v.get("06", 0), total, v.get("06.181", 0), v.get("06.182", 0))] if total else None


def buscar(r, ano, ids, prazo=1e9):
    """Consulta uma prefeitura por segundo e guarda em r["anos"][ano]; devolve as falhas."""
    ini, falhas = time.time(), 0
    q = r.setdefault("anos", {}).setdefault(str(ano), {})
    for i in ids:
        t = time.time()
        if t - ini > prazo:
            break
        try:
            v = ler_dca(baixar_json(API.format(ano, i), tentativas=2, espera=30)["items"])
            if v:
                q[i] = v
        except Exception:  # noqa: BLE001 - fica o dado anterior desta cidade
            falhas += 1
        time.sleep(max(0, 1 - (time.time() - t)))
    return falhas


def do_dia(ids, tem, dia, n=POR_DIA):
    """Primeiro as cidades que faltam no ano; o resto do lote confere, em rodízio, as que já enviaram."""
    def roda(l):
        k = dia * n % len(l) if l else 0
        return l[k:] + l[:k]
    return (roda([i for i in ids if i not in tem]) + roda([i for i in ids if i in tem]))[:n]


def coletar(status):
    nome = "Tesouro Nacional: segurança nas prefeituras"
    r = ler("prefeituras.json") or {}
    try:
        ids = sorted(i for i in ler("seguranca.json")["cidadesNomes"] if i != BRASILIA)
        ano, dia = agora().year - 1, agora().timetuple().tm_yday
        lote = do_dia(ids, r.get("anos", {}).get(str(ano), {}), dia)
        if (f := buscar(r, ano, lote, 150)) > len(lote) / 2:
            raise RuntimeError(f"{f} de {len(lote)} consultas falharam; ficam os dados anteriores")
        r["anos"] = {a: q for a, q in r["anos"].items() if q}
        r["gerado_em"] = agora().isoformat(timespec="minutes")
        gravar("prefeituras.json", r)
        a = max(r["anos"])
        status(nome, True, f"{len(r['anos'][a])} de {len(ids)} cidades em {a}")
    except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
        status(nome, False, str(e) or repr(e))
