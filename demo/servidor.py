"""
Servidor de demonstração do parser.

Abre uma porta local e serve uma página para testar frases em Português
Controlado. Usa apenas a biblioteca padrão do Python (mais o spaCy, que o
parser já precisa).

Uso:
    python demo/servidor.py            # http://localhost:8000
    python demo/servidor.py --porta 5000
    python demo/servidor.py --host 0.0.0.0   # acessível na rede local
"""

import argparse
import ast as pyast
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PASTA_DEMO = Path(__file__).resolve().parent
PASTA_PROJETO = PASTA_DEMO.parent
sys.path.insert(0, str(PASTA_PROJETO))

import parser as lnc  # noqa: E402  (o parser.py do projeto)


def carregar_exemplos():
    """Lê a lista `frases` do bloco de testes do parser.py, sem a duplicar aqui."""
    codigo = (PASTA_PROJETO / "parser.py").read_text(encoding="utf-8")
    for no in pyast.walk(pyast.parse(codigo)):
        if (
            isinstance(no, pyast.Assign)
            and any(isinstance(t, pyast.Name) and t.id == "frases" for t in no.targets)
        ):
            frases = pyast.literal_eval(no.value)
            break
    else:
        return []

    # A ordem da lista segue o relatório: 6 exemplos, 32 + 32 do corpus, 12 inválidas
    grupos = [
        ("Exemplos do relatório (6.4.2)", frases[0:6]),
        ("Corpus — Domínio I: Controlo de Acesso", frases[6:38]),
        ("Corpus — Domínio II: Auditoria Transacional", frases[38:70]),
        ("Frases inválidas (Tabela 1)", frases[70:]),
    ]
    return [{"grupo": nome, "frases": lista} for nome, lista in grupos if lista]


def analisar(frase):
    resultado = lnc.analisar_frase(frase)
    arvore = resultado["AST"]
    dominio = lnc.escolher_dominio(frase, arvore)
    if dominio == "II":
        saida = lnc.visitor_auditoria(arvore)
    else:
        saida = lnc.visitor_controlo_acesso(arvore)

    tokens = [
        {
            "i": t.i,
            "texto": t.text,
            "lema": t.lemma_,
            "pos": t.pos_,
            "dep": t.dep_,
            "cabeca": t.head.i,
        }
        for t in lnc.nlp(frase)
    ]

    return {
        "frase": frase,
        "ast": arvore,
        "alertas": resultado["Alertas"],
        "dominio": dominio,
        "saida": saida,
        "tokens": tokens,
    }


EXEMPLOS = carregar_exemplos()


class Pedido(BaseHTTPRequestHandler):
    def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
        if isinstance(corpo, (dict, list)):
            corpo = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html = (PASTA_DEMO / "index.html").read_bytes()
            self._enviar(200, html, "text/html; charset=utf-8")
        elif self.path == "/api/exemplos":
            self._enviar(200, EXEMPLOS)
        else:
            self._enviar(404, {"erro": "não encontrado"})

    def do_POST(self):
        if self.path != "/api/analisar":
            self._enviar(404, {"erro": "não encontrado"})
            return
        try:
            tamanho = int(self.headers.get("Content-Length", 0))
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
            frases = dados.get("frases") or [dados.get("frase", "")]
            frases = [f.strip() for f in frases if f and f.strip()]
            if not frases:
                self._enviar(400, {"erro": "Escreva pelo menos uma frase."})
                return
            self._enviar(200, [analisar(f) for f in frases[:200]])
        except Exception as erro:  # mostra o erro na página em vez de rebentar
            self._enviar(500, {"erro": str(erro)})

    def log_message(self, formato, *args):
        sys.stderr.write("  %s\n" % (formato % args))


def main():
    argumentos = argparse.ArgumentParser(description="Demonstração do parser LNC")
    argumentos.add_argument("--host", default="127.0.0.1")
    argumentos.add_argument("--porta", type=int, default=8000)
    opcoes = argumentos.parse_args()

    servidor = ThreadingHTTPServer((opcoes.host, opcoes.porta), Pedido)
    print(f"Demo disponível em http://{opcoes.host}:{opcoes.porta}  (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nA terminar.")


if __name__ == "__main__":
    main()
