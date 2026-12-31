"""Decide se está na hora de coletar. O GitHub atrasa ou pula horários marcados; por isso o robô acorda
várias vezes por dia e só coleta se ainda não houve coleta desde o último horário que já passou."""
import json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

BRASILIA = timezone(timedelta(hours=-3))
HORARIOS = ((5, 0), (12, 0), (18, 40))  # Brasília: antes de o dia começar, meio-dia e depois das divulgações


def ultimo_horario(agora):
    dias = (agora, agora - timedelta(days=1))
    return max(m for d in dias for h, n in HORARIOS if (m := d.replace(hour=h, minute=n, second=0, microsecond=0)) <= agora)


def precisa(gerado_em, agora):
    try:
        ultima = datetime.fromisoformat(gerado_em)
    except (TypeError, ValueError):
        return True
    return ultima < ultimo_horario(agora.astimezone(BRASILIA))


if __name__ == "__main__":
    try:
        g = json.loads((Path(__file__).resolve().parent.parent / "data/status.json").read_text(encoding="utf-8")).get("gerado_em")
    except (OSError, ValueError):
        g = None
    r = precisa(g, datetime.now(BRASILIA))
    print(f"coletar={'sim' if r else 'nao'}")
    print(f"Última coleta: {g}", file=sys.stderr)
