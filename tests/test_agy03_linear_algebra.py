"""Scientific and pedagogical qualification tests for AGY.03 Linear Algebra."""

from fastapi.testclient import TestClient
from mathmentor.api.main import app

client = TestClient(app)


def test_determinant_and_inverse_of_2x2_and_singular_matrix():
    # 1. Determinant of [[2,1],[3,4]] = 5
    det_ok = client.post(
        "/api/linear/verify-matrix",
        json={"rows": [[2, 1], [3, 4]], "operation": "determinant", "proposed": "5"},
    )
    assert det_ok.status_code == 200
    assert det_ok.json()["verified"] is True

    # 2. Inverse of [[2,1],[3,4]] with exact rationals
    inv_ok = client.post(
        "/api/linear/verify-matrix",
        json={
            "rows": [[2, 1], [3, 4]],
            "operation": "inverse",
            "proposed": [["4/5", "-1/5"], ["-3/5", "2/5"]],
        },
    )
    assert inv_ok.status_code == 200
    assert inv_ok.json()["verified"] is True

    # 3. Singular matrix [[1,2],[2,4]]
    singular = client.post(
        "/api/linear/matrix",
        json={"rows": [[1, 2], [2, 4]], "operation": "inverse"},
    )
    assert singular.status_code == 422


def test_rectangular_multiplication_and_incompatible_dimensions():
    # 4. Compatible rectangular multiplication (2x3) * (3x2)
    mult = client.post(
        "/api/linear/matrix",
        json={
            "rows": [[1, 2, 0], [0, 1, 1]],
            "operation": "multiply",
            "other": [[1, 0], [2, 1], [3, 4]],
        },
    )
    assert mult.status_code == 200
    assert mult.json()["result"] == [[5, 2], [5, 5]]

    # 5. Incompatible dimensions rejected
    bad_dim = client.post(
        "/api/linear/matrix",
        json={"rows": [[1, 2], [3, 4]], "operation": "multiply", "other": [[1, 2, 3]]},
    )
    assert bad_dim.status_code == 422


def test_linear_systems_unique_inconsistent_and_infinite_equivalent_parametrizations():
    # 6. Unique solution
    unique = client.post(
        "/api/linear/solve",
        json={"coefficients": [[2, 1], [3, 4]], "values": [5, 11], "proposed": ["9/5", "7/5"]},
    )
    assert unique.status_code == 200
    assert unique.json()["verified"] is True
    assert unique.json()["status"] == "unique_solution"

    # 7. Inconsistent system
    incomp = client.post(
        "/api/linear/solve",
        json={"coefficients": [[1, 2], [2, 4]], "values": [3, 5], "proposed": "inconsistent"},
    )
    assert incomp.status_code == 200
    assert incomp.json()["verified"] is True
    assert incomp.json()["status"] == "inconsistent"

    # 8. Infinite solutions: accept equivalent parametrization s instead of t_1
    inf_ok = client.post(
        "/api/linear/solve",
        json={"coefficients": [[1, 2], [2, 4]], "values": [3, 6], "proposed": ["3 - 2*s", "s"]},
    )
    assert inf_ok.status_code == 200
    assert inf_ok.json()["verified"] is True
    assert inf_ok.json()["status"] == "infinite_solutions"

    # Wrong answer hides solution and returns 3 distinct hints
    hints = set()
    for lvl in (1, 2, 3):
        bad = client.post(
            "/api/linear/solve",
            json={
                "coefficients": [[1, 2], [2, 4]],
                "values": [3, 6],
                "proposed": ["0", "0"],
                "language": "fr",
                "hint_level": lvl,
                "reveal_answer": False,
            },
        ).json()
        assert bad["verified"] is False
        assert bad["expected"] is None
        hints.add(bad["hint"])
    assert len(hints) == 3


def test_rectangular_rank_exact_fractions_and_operations():
    # 9. Rank of rectangular matrix
    rank_res = client.post(
        "/api/linear/matrix",
        json={"rows": [[1, 2, 3], [2, 4, 6]], "operation": "rank"},
    )
    assert rank_res.status_code == 200
    assert rank_res.json()["result"] == 1

    # 10. Exact rational arithmetic
    frac_add = client.post(
        "/api/linear/matrix",
        json={"rows": [["1/2", "1/3"]], "operation": "add", "other": [["1/6", "2/3"]]},
    )
    assert frac_add.status_code == 200
    assert frac_add.json()["result"] == [["2/3", 1]]

    # Scalar multiply & subtract & REF
    sub = client.post(
        "/api/linear/matrix",
        json={"rows": [[5, 3]], "operation": "subtract", "other": [[2, 1]]},
    )
    assert sub.status_code == 200
    assert sub.json()["result"] == [[3, 2]]

    sc = client.post(
        "/api/linear/matrix",
        json={"rows": [[2, 4]], "operation": "scalar_multiply", "scalar": "1/2"},
    )
    assert sc.status_code == 200
    assert sc.json()["result"] == [[1, 2]]

    ref = client.post(
        "/api/linear/matrix",
        json={"rows": [[2, 1], [4, 5]], "operation": "ref"},
    )
    assert ref.status_code == 200
    assert len(ref.json()["steps"]) >= 1


def test_eigenvalues_multiplicity_and_non_diagonalizable():
    # 11. Eigenvalues and multiplicities
    eig = client.post(
        "/api/linear/matrix",
        json={"rows": [[4, 1], [2, 3]], "operation": "eigen", "field": "real"},
    )
    assert eig.status_code == 200
    data = eig.json()
    assert data["diagonalizable"] is True
    assert data["field"] == "real"
    assert {item["eigenvalue"] for item in data["result"]} == {"2", "5"}

    # 12. Non-diagonalizable Jordan block [[1,1],[0,1]]
    nondiag = client.post(
        "/api/linear/matrix",
        json={"rows": [[1, 1], [0, 1]], "operation": "eigen", "field": "real"},
    )
    assert nondiag.status_code == 200
    nd = nondiag.json()
    assert nd["diagonalizable"] is False
    assert nd["result"][0]["algebraic_multiplicity"] == 2
    assert nd["result"][0]["geometric_multiplicity"] == 1


def test_malicious_inputs_and_size_bounds():
    bad_expr = client.post(
        "/api/linear/matrix",
        json={"rows": [["__import__('os').system('id')", "1"]], "operation": "rank"},
    )
    assert bad_expr.status_code == 422

    too_big = client.post(
        "/api/linear/matrix",
        json={"rows": [[1] * 9] * 9, "operation": "rank"},
    )
    assert too_big.status_code == 422

    eigen_too_big = client.post(
        "/api/linear/matrix",
        json={"rows": [[1, 0, 0, 0, 0]] * 5, "operation": "eigen"},
    )
    assert eigen_too_big.status_code == 422
