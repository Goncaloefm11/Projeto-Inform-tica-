from regras_negocio.models import Modalidade
from regras_negocio.parser_simbolico.parser import ParserSimbolico


def test_permissao_e_sinonimo():
    ast = ParserSimbolico().analisar("O utilizador pode apagar ficheiros.")
    assert ast.modalidade == Modalidade.PERMISSAO
    assert ast.acao == "ELIMINAR"
    assert ast.recurso == "ficheiros"


def test_proibicao_condicao_e_restricao():
    ast = ParserSimbolico().analisar("O gestor não pode apagar faturas superiores a 150 euros.")
    assert ast.modalidade == Modalidade.PROIBICAO
    assert ast.acao == "ELIMINAR"
    assert ast.restricao == "superiores a 150 euros"


def test_frase_sem_modalidade_produz_alerta():
    ast = ParserSimbolico().analisar("O sistema mostra relatórios.")
    assert ast.acao == "MOSTRAR"
    assert ast.modalidade == Modalidade.DESCONHECIDA
    assert ast.alertas


def test_sujeito_ambiguo_e_regra_generica():
    ast = ParserSimbolico().analisar("Alguém deve aprovar o relatório.")
    assert any("indeterminado" in alerta for alerta in ast.alertas)
    assert any("excessivamente genérica" in alerta for alerta in ast.alertas)
    assert ast.flags == ["OBRIGAÇÃO"]
