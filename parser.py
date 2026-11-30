import spacy
import json

nlp = spacy.load("pt_core_news_sm")


# ============================================================
# VOCABULÁRIO CONTROLADO
# ============================================================

NORMALIZADOR_ACOES = {
    "apagar": "ELIMINAR",
    "remover": "ELIMINAR",
    "eliminar": "ELIMINAR",

    "enviar": "ENVIAR",
    "mandar": "ENVIAR",
    "emitir": "ENVIAR",

    "criar": "CRIAR",
    "fazer": "CRIAR",
    "gerar": "CRIAR",

    "aprovar": "APROVAR",
    "validar": "APROVAR",

    "consultar": "CONSULTAR",
    "aceder": "CONSULTAR",
    "ler": "CONSULTAR",

    "mostrar": "MOSTRAR",
    "listar": "MOSTRAR",
    "identificar": "MOSTRAR"
}


PRONOMES_AMBIGUOS = [
    "ele",
    "ela",
    "eles",
    "elas",
    "isto",
    "isso",
    "aquilo",
    "alguém"
]


# ============================================================
# VALIDAÇÃO DETERMINÍSTICA
# ============================================================

def validar_ast(ast, alertas):

    erros = []

    # ----------------------------------------
    # REGRA 1 - tem de existir sujeito
    # ----------------------------------------

    if "Sujeito" not in ast:
        erros.append(
            "A frase não possui um sujeito explícito."
        )

    # ----------------------------------------
    # REGRA 2 - tem de existir ação
    # ----------------------------------------

    if "Ação" not in ast:
        erros.append(
            "A frase não possui uma ação reconhecida."
        )

    # ----------------------------------------
    # REGRA 3 - ação tem de ter recurso
    # ----------------------------------------

    if "Ação" in ast and "Recurso_Base" not in ast:
        erros.append(
            f"A ação '{ast['Ação']}' necessita de um recurso."
        )

    # ----------------------------------------
    # REGRA 4 - regras deônticas
    # ----------------------------------------

    if "Operador" not in ast:
        erros.append(
            "Não foi encontrado operador deôntico "
            "(pode, não pode, deve, tem de)."
        )

    # ----------------------------------------
    # REGRA 5 - ações perigosas
    # isto é aviso, não erro
    # ----------------------------------------

    if ast.get("Ação") == "ELIMINAR":
        alertas.append(
            "Alerta: ELIMINAR é uma ação destrutiva."
        )

    # ----------------------------------------
    # REGRA 6 - ENVIAR precisa de destino
    # ----------------------------------------

    if ast.get("Ação") == "ENVIAR":

        if "Destino" not in ast:
            erros.append(
                "A ação ENVIAR necessita de um destino."
            )

    return erros


# ============================================================
# PARSER
# ============================================================

def analisar_frase_nlp_augmented(frase):

    doc = nlp(frase)

    ast = {}
    alertas = []

    sujeito = None
    operador_deontico = None
    acao = None

    # ========================================================
    # 1. SPACY - DESCOBRE ENTIDADES
    # ========================================================

    entidades = {}

    for ent in doc.ents:

        if ent.label_ not in entidades:
            entidades[ent.label_] = []

        entidades[ent.label_].append(ent.text)

    if entidades:
        ast["Contexto_Entidades"] = entidades


    # ========================================================
    # 2. SPACY - ANALISA A FRASE
    # ========================================================

    for token in doc:

        # ----------------------------------------------------
        # A. SUJEITO
        # ----------------------------------------------------

        if "subj" in token.dep_:

            if token.text.lower() in PRONOMES_AMBIGUOS:

                alertas.append(
                    f"Ambiguidade: o pronome "
                    f"'{token.text}' não identifica "
                    f"explicitamente o agente."
                )

            else:

                sujeito = " ".join(
                    [
                        t.text
                        for t in token.subtree
                    ]
                ).strip()


        # ----------------------------------------------------
        # B. OPERADOR DEÔNTICO
        # ----------------------------------------------------

        elif token.lemma_.lower() in ["poder", "dever", "ter"]:

            lema_operador = token.lemma_.lower()
            # Procura "não" próximo do operador
            negacao = any(
                t.text.lower() == "não"
                for t in doc[
                    max(0, token.i - 2):
                    token.i + 2
                ]
            )

            if token.lemma_ == "poder":

                if negacao:
                    operador_deontico = "PROIBICAO"

                else:
                    operador_deontico = "PERMISSAO"

            elif token.lemma_ in ["dever", "ter"]:

                operador_deontico = "OBRIGACAO"


        # ----------------------------------------------------
        # C. AÇÃO
        # ----------------------------------------------------

        elif (
            token.pos_ == "VERB"
            and token.dep_ in [
                "ROOT",
                "xcomp",
                "ccomp"
            ]
        ):

            verbo_encontrado = token.lemma_.lower()

            acao = NORMALIZADOR_ACOES.get(
                verbo_encontrado
            )

            # Se não está na LNC, não inventamos uma ação
            if acao is None:

                alertas.append(
                    f"Ação desconhecida: "
                    f"'{verbo_encontrado}' não pertence "
                    f"ao vocabulário controlado."
                )

            else:

                # --------------------------------------------
                # RECURSO
                # --------------------------------------------

                for child in token.children:

                    if child.dep_ in ["obj", "obl"]:

                        ast["Recurso_Base"] = (
                            child.lemma_.lower()
                        )

                        # Guarda texto completo
                        recurso_completo = " ".join(
                            [
                                t.text
                                for t in child.subtree
                            ]
                        ).strip()

                        ast["Recurso_Completo"] = (
                            recurso_completo
                        )


        # ----------------------------------------------------
        # D. CONDIÇÃO
        # ----------------------------------------------------

        if token.dep_ == "advcl":

            marcadores = [
                child.text.lower()
                for child in token.children
                if child.dep_ == "mark"
            ]

            if any(
                marcador in ["se", "quando", "caso"]
                for marcador in marcadores
            ):

                ast["Condição"] = " ".join(
                    [
                        t.text
                        for t in token.subtree
                    ]
                ).strip()


    # ========================================================
    # 3. CONSTRUÇÃO DA AST
    # ========================================================

    if sujeito:
        ast["Sujeito"] = sujeito

    if operador_deontico:
        ast["Operador"] = operador_deontico

    if acao:
        ast["Ação"] = acao


    # ========================================================
    # 4. VALIDAÇÃO DETERMINÍSTICA DA AST
    # ========================================================

    erros = validar_ast(
        ast,
        alertas
    )


    # ========================================================
    # 5. RESULTADO
    # ========================================================

    if erros:

        return {
            "Valida": False,
            "AST": ast,
            "Erros": erros,
            "Alertas": alertas
        }

    return {
        "Valida": True,
        "AST": ast,
        "Erros": [],
        "Alertas": alertas
    }


# ============================================================
# TESTES
# ============================================================

frases_teste = [

    "O administrador pode remover os utilizadores inativos.",

    "O administrador não pode remover os utilizadores ativos.",

    "O gestor deve aprovar o pedido.",

    "Ele pode apagar o ficheiro.",

    "Pode apagar o ficheiro.",

    "O administrador pode apagar."
]


print(
    "=== PARSER HÍBRIDO CNL ===\n"
)


for frase in frases_teste:

    print(
        f"Frase: '{frase}'"
    )

    resultado = analisar_frase_nlp_augmented(
        frase
    )

    print(
        json.dumps(
            resultado,
            ensure_ascii=False,
            indent=2
        )
    )

    print(
        "-" * 60
    )