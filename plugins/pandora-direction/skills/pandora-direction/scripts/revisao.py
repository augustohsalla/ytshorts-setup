"""Ficha editorial local. Não chama modelos nem altera os insumos da colagem."""
import argparse
import hashlib
import json
from pathlib import Path


CRITERIOS = {
    "roteiro": ("gancho", "clareza", "progressao", "desfecho", "cta"),
    "estetica": ("primeiro_quadro", "identidade", "leitura", "sincronia", "adequacao"),
}


def ficha(spec, direcao):
    dados = json.dumps([spec, direcao], sort_keys=True, ensure_ascii=False).encode()
    return {
        "video": spec["id"],
        "insumos": hashlib.sha256(dados).hexdigest(),
        "voz": spec.get("voice", {}).get("voice_id"),
        "gancho": direcao["gancho"],
        "fecho": direcao["fecho"],
        "credito_prova": direcao.get("credito_prova"),
        "estilo_e_motivo": "",
        "versao": "",
        "evidencia_com_tempo": "",
        "fragilidade_e_ajuste": "",
        "escuta": "pendente",
        **{grupo: dict.fromkeys(itens) for grupo, itens in CRITERIOS.items()},
    }


def calcular(revisao, atual):
    for campo in ("video", "insumos"):
        if revisao.get(campo) != atual[campo]:
            raise ValueError("Vídeo, roteiro ou direção mudou. Gere uma ficha nova.")
    if revisao.get("escuta") not in ("pendente", "conferida", "reprovada"):
        raise ValueError("Informe a situação da escuta.")
    resultado = {}
    for grupo, itens in CRITERIOS.items():
        valores = revisao[grupo]
        if not isinstance(valores, dict) or set(valores) != set(itens):
            raise ValueError(f"Critérios incorretos em {grupo}")
        for nome, v in valores.items():
            if v is not None and (type(v) not in (float, int) or v not in (0, .5, 1, 1.5, 2)):
                raise ValueError(f"{nome} deve valer de 0 a 2 em passos de 0,5 ou null")
        pendentes = [i for i in itens if valores[i] is None]
        if grupo == "estetica" and revisao["escuta"] != "conferida":
            pendentes.append("escuta " + revisao["escuta"])
        resultado[grupo] = {
            "nota_de_10": None if pendentes else sum(valores.values()),
            "pendencias": pendentes,
        }
    return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("direcao", type=Path)
    parser.add_argument("--avaliar", type=Path)
    parser.add_argument("--criar", type=Path)
    args = parser.parse_args()
    if args.criar and args.avaliar:
        parser.error("Escolha criar ou avaliar a ficha.")

    def ler(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    try:
        atual = ficha(ler(args.spec), ler(args.direcao))
        if args.avaliar:
            atual = calcular(ler(args.avaliar), atual)
        texto = json.dumps(atual, ensure_ascii=False, indent=2)
        if args.criar:
            with args.criar.open("x", encoding="utf-8") as f:
                f.write(texto + "\n")
        else:
            print(texto)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
