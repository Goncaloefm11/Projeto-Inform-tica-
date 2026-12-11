import json
import spacy
 
# Carrega o modelo de português do spaCy
nlp = spacy.load("pt_core_news_sm")
 
# 1. Normalização de verbos (sinónimos -> ação canónica)
SINONIMOS = {
    "apagar": "ELIMINAR",
    "remover": "ELIMINAR",
    "eliminar": "ELIMINAR",
    "mandar": "ENVIAR",
    "enviar": "ENVIAR",
    "aprovar": "APROVAR",
    "listar": "LISTAR",
    "mostrar": "MOSTRAR",
    "criar": "CRIAR",
}
 
PRONOMES_AMBIGUOS = {"ele", "ela", "eles", "elas", "isto", "isso", "aquilo"}
 
# Verbos de comando do Domínio II (consultas, visualizações e notificações do sistema)
ACOES_DOMINIO_II = {"LISTAR", "MOSTRAR", "IDENTIFICAR", "CRIAR", "FAZER", "ENVIAR"}
ACOES_VISUALIZACAO = {"CRIAR", "FAZER"}
 
 
def pluralizar(palavra):
    """Plural simples em português, usado para o nome das tabelas SQL."""
    if palavra.endswith("ão"):
        return palavra[:-2] + "ões"
    if palavra.endswith(("r", "z", "s")):
        return palavra + "es"
    return palavra + "s"
 
 
# 2. Parser simples com spaCy
def analisar_frase(frase):
    doc = nlp(frase)
    ast = {}
    alertas = []
 
    for token in doc:
        # Sujeito
        if "subj" in token.dep_ and "Sujeito" not in ast:
            ast["Sujeito"] = " ".join(t.text for t in token.subtree)
            if token.text.lower() in PRONOMES_AMBIGUOS:
                alertas.append(f"Ambiguidade: quem é '{token.text}'?")
 
        # Operador deôntico (pode, não pode, deve, tem de)
        elif token.lemma_.lower() in ["poder", "dever", "ter"] and "Operador" not in ast:
            negacao = any(t.text.lower() == "não" for t in doc[max(0, token.i - 2):token.i])
            ast["Operador"] = f"não {token.text}" if negacao else token.text
 
        # Verbo principal (Ação) + Recurso + Tempo
        elif token.pos_ == "VERB" and token.dep_ in ["ROOT", "xcomp"] and "Acao" not in ast:
            lema = token.lemma_.lower()
            ast["Acao"] = SINONIMOS.get(lema, lema.upper())
 
            for child in token.children:
                if child.dep_ == "obj" and "Recurso" not in ast:
                    ast["Recurso"] = child.lemma_.lower()
                elif child.dep_ == "obl" and "Contexto" not in ast:
                    ast["Contexto"] = " ".join(t.text for t in child.subtree)
 
        # Condição ("se...")
        if token.dep_ == "advcl" and "Condicao" not in ast:
            if any(c.text.lower() in ["se", "quando", "caso"] for c in token.children):
                ast["Condicao"] = " ".join(t.text for t in token.subtree)
 
    # Alertas (regras de negócio / segurança)
    if ast.get("Acao") == "ELIMINAR" and "não" not in ast.get("Operador", ""):
        alertas.append("Aviso de Segurança: 'ELIMINAR' é uma ação destrutiva.")
 
    if ast.get("Acao") == "ENVIAR" and "para" not in frase.lower() and "@" not in frase:
        alertas.append("Regra de Negócio: 'ENVIAR' precisa de um destinatário.")
 
    return {"AST": ast, "Alertas": alertas}
 
def visitor_controlo_acesso(ast):
    """Domínio I: converte a AST numa política de acesso."""
    operador = ast.get("Operador", "").lower()
    efeito = "DENY" if "não" in operador else ("OBLIGATION" if operador in ["deve", "tem"] else "ALLOW")
    return {
        "Dominio": "Controlo de Acesso",
        "Efeito": efeito,
        "Sujeito": ast.get("Sujeito"),
        "Acao": ast.get("Acao"),
        "Recurso": ast.get("Recurso"),
        "Condicao": ast.get("Condicao"),
    }
 
 
def visitor_auditoria(ast):
    """Domínio II: converte a AST numa regra reativa, visualização ou consulta analítica."""
    recurso = ast.get("Recurso", "evento")
    condicao = ast.get("Condicao") or ""
    if condicao.lower().startswith("se "):
        return {
            "Dominio": "Auditoria Transacional",
            "Tipo": "Regra Reativa",
            "Evento": condicao,
            "Acao": ast.get("Acao"),
            "Recurso": recurso,
        }
    if ast.get("Acao") == "ENVIAR":
        return {
            "Dominio": "Auditoria Transacional",
            "Tipo": "Notificação",
            "Acao": "ENVIAR",
            "Recurso": recurso,
        }
    if ast.get("Acao") in ACOES_VISUALIZACAO:
        return {
            "Dominio": "Auditoria Transacional",
            "Tipo": "Visualização",
            "Grafico": recurso,
            "Contexto": ast.get("Contexto"),
        }
    return {
        "Dominio": "Auditoria Transacional",
        "Tipo": "Consulta Analítica",
        "Query": f"SELECT * FROM {pluralizar(recurso)};",
        "Contexto": ast.get("Contexto"),
    }
 
 
def escolher_dominio(frase, ast):
    """Bifurcação: regras reativas ("Se ...") e comandos do sistema pertencem ao Domínio II."""
    if frase.strip().lower().startswith("se "):
        return "II"
    if ast.get("Sujeito", "").lower() == "o sistema" and ast.get("Acao") in ACOES_DOMINIO_II:
        return "II"
    return "I"
 
 
# 4. Testes
if __name__ == "__main__":
    frases = [
        # Domínio I — Controlo de Acesso
        "O utilizador pode apagar o ficheiro se tiver permissões de administração.",
        "O gestor pode aprovar devoluções na próxima semana.",
        "Ele deve mandar o relatório.",
        # Domínio II — Auditoria Transacional
        "O sistema lista as transações no último mês.",
        "O sistema mostra a quantidade de anulações por operador no último mês.",
        "Se ele anular talões, o sistema envia um email.",

        # Corpus do Domínio I (Secção 5.1)
        # 5.1.1 Permissões
        "O administrador pode criar utilizadores.",
        "O administrador pode eliminar utilizadores.",
        "O administrador pode alterar permissões.",
        "O utilizador pode consultar o seu perfil.",
        "O utilizador pode consultar um pedido.",
        "O utilizador pode alterar um pedido se possuir permissão de edição.",
        "O utilizador autenticado pode aceder ao sistema.",
        "O utilizador com permissão de leitura pode consultar os dados.",
        "O gestor pode aprovar pedidos.",
        "O administrador pode consultar os registos do sistema.",
        # 5.1.2 Proibições
        "O utilizador não pode aceder ao sistema sem autenticação.",
        "O utilizador não pode alterar um pedido sem permissão de edição.",
        "O utilizador não pode eliminar um pedido sem permissão de eliminação.",
        "O utilizador não pode alterar permissões sem perfil de administrador.",
        "O utilizador não pode aceder a dados confidenciais sem autorização.",
        "O utilizador não autenticado não pode aceder ao sistema.",
        "O utilizador com perfil de leitura não pode alterar dados.",
        "O utilizador não pode consultar dados de outro utilizador sem autorização.",
        # 5.1.3 Obrigações
        "O utilizador tem de se autenticar antes de aceder aos dados.",
        "O administrador tem de se autenticar antes de alterar permissões.",
        "O utilizador tem de possuir uma conta ativa para aceder ao sistema.",
        "O utilizador tem de confirmar a identidade antes de alterar a palavra-passe.",
        "O administrador tem de possuir permissão de gestão para criar utilizadores.",
        "O utilizador tem de terminar a sessão depois de utilizar o sistema.",
        # 5.1.4 Condições
        "O utilizador pode alterar o pedido se possuir permissão de edição.",
        "O utilizador pode consultar os dados se estiver autenticado.",
        "O administrador pode eliminar um utilizador se possuir permissão de gestão.",
        "O utilizador pode aceder ao recurso se possuir autorização.",
        "O utilizador não pode aceder ao recurso se a conta estiver bloqueada.",
        "O utilizador não pode alterar dados se a sessão tiver expirado.",
        "O utilizador pode descarregar o documento se possuir permissão de leitura.",
        "O utilizador pode aprovar o pedido se possuir perfil de gestor.",

        # Corpus do Domínio II (Secção 5.2)
        # 5.2.1 Anulações de Linha e Transação
        "O sistema mostra a quantidade de anulações por operador no último mês.",
        "O sistema lista as transações onde o valor acumulado de anulações foi superior a 150 euros.",
        "O sistema faz um gráfico de barras com o top 10 de operadores com maior taxa de anulação de linhas.",
        "O sistema cria um gráfico temporal com a evolução diária de talões anulados por loja.",
        "Se um operador anular mais de 5 talões no mesmo turno, o sistema envia um email de alerta com o relatório para o supervisor.",
        "O sistema lista os operadores com mais de 10 anulações de linha no mesmo turno.",
        "O sistema mostra o valor acumulado de anulações por loja na última semana.",
        "Se o valor acumulado de anulações for superior a 300 euros então o sistema envia um email de alerta para o supervisor de loja.",
        # 5.2.2 Devoluções Atípicas
        "O sistema mostra o total de reembolsos em numerário sem talão de compra nos últimos 30 dias.",
        "O sistema lista os clientes com mais de 3 devoluções no mesmo mês.",
        "O sistema cria um gráfico circular com a distribuição de devoluções por método de reembolso.",
        "O sistema faz um gráfico de dispersão correlacionando o valor das devoluções com a hora do dia.",
        "Se um cliente solicitar mais de 3 devoluções na mesma semana então o sistema envia um email para a equipa de auditoria.",
        "O sistema mostra o valor total de devoluções por loja no último mês.",
        "O sistema lista as devoluções sem talão de compra superiores a 50 euros.",
        "Se o valor da devolução for superior a 200 euros então o sistema envia um aviso por email para a equipa de auditoria.",
        # 5.2.3 Alterações de Preço de Venda a Público (PVP)
        "O sistema mostra todos os artigos com alteração manual de PVP superior a 20 por cento na última semana.",
        "O sistema lista os operadores que executaram reduções de PVP sem registo de motivo.",
        "O sistema faz um gráfico de linhas comparando a margem esperada versus a margem real após alterações de PVP.",
        "O sistema mostra um mapa de calor das lojas com maior volume de descontos manuais no preço.",
        "Se o valor do desconto manual exceder 15 euros então o sistema envia um aviso por email para o supervisor de loja com os detalhes da transação.",
        "O sistema lista os artigos com mais de 3 alterações de PVP no mesmo dia.",
        "O sistema mostra a margem real por loja na última semana.",
        "Se um operador registar mais de 5 reduções de PVP no mesmo turno então o sistema envia um email para o supervisor.",
        # 5.2.4 Vendas
        "O sistema mostra a quantidade de clientes com mais de 5 transações completadas por mês nos últimos 5 meses.",
        "O sistema identifica os cartões de fidelização associados a compras em mais de 2 terminais na mesma hora.",
        "O sistema cria um histograma do número de transações rejeitadas por POS.",
        "O sistema faz um gráfico de barras com a velocidade média de vendas por operador durante os períodos de pico.",
        "Se um terminal registar mais de 3 transações rejeitadas consecutivas então o sistema envia um email para o supervisor.",
        "O sistema mostra o total de vendas por terminal no último mês.",
        "O sistema lista os cartões de fidelização com mais de 10 transações na mesma semana.",
        "Se um terminal registar mais de 10 transações rejeitadas no mesmo turno então o sistema envia um email de alerta para o supervisor de loja.",

        # Exemplos negativos (Tabela 1)
        # Domínio I
        "Ela pode remover isso.",
        "Ele não pode aceder.",
        "Alguém pode eliminar os dados.",
        "O estagiário pode remover registos.",
        "O utilizador apaga o pedido.",
        "O gestor deve mandar o relatório para o supervisor.",
        # Domínio II
        "O sistema envia o relatório.",
        "Ele lista as transações.",
        "O sistema mostra isso no último mês.",
        "O sistema lista coisas.",
        "O sistema mostra as devoluções.",
        "O sistema apaga as transações no último mês.",
    ]
 
    for frase in frases:
        print(f"\nFrase: {frase}")
        resultado = analisar_frase(frase)
        print("AST:", json.dumps(resultado, ensure_ascii=False, indent=2))
 
        # Escolhe o "Visitor" consoante o domínio
        ast = resultado["AST"]
        if escolher_dominio(frase, ast) == "II":
            print("Saída:", json.dumps(visitor_auditoria(ast), ensure_ascii=False, indent=2))
        else:
            print("Saída:", json.dumps(visitor_controlo_acesso(ast), ensure_ascii=False, indent=2))
