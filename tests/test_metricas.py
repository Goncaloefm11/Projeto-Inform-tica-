from avaliacao.metricas import cohens_kappa


def test_kappa_perfeita():
    assert cohens_kappa(["OK", "NOK"], ["OK", "NOK"]) == 1.0


def test_kappa_acordo_aleatorio():
    assert cohens_kappa(["OK", "NOK"], ["NOK", "OK"]) < 0
