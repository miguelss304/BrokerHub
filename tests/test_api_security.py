import os
import subprocess
import sys
import unittest
from unittest.mock import patch

os.environ["JWT_SECRET_KEY"] = "unit-test-only-secret-key-with-at-least-32-bytes"
os.environ["BROKERHUB_CORS_ORIGINS"] = "http://localhost:8501"

from fastapi import HTTPException
from fastapi.testclient import TestClient

import main


class ApiSecurityTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def test_sensitive_routes_require_authentication(self):
        order = {
            "id_cuenta": 1,
            "ticker": "ABC",
            "tipo_orden": "COMPRA",
            "cantidad": 1,
            "precio_limite": 10,
        }

        self.assertEqual(self.client.get("/clientes").status_code, 401)
        self.assertEqual(self.client.post("/ordenes", json=order).status_code, 401)
        self.assertEqual(self.client.get("/ordenes/1").status_code, 401)

    def test_clients_only_see_their_own_profile(self):
        with patch.object(main, "consultar", return_value=[]) as consultar:
            main.listar_clientes({"id_cliente": 7, "rol": "CLIENTE"})

        query, params = consultar.call_args.args
        self.assertIn("WHERE id_cliente = %s", query)
        self.assertEqual(params, (7,))

    def test_admin_can_list_all_clients(self):
        with patch.object(main, "consultar", return_value=[]) as consultar:
            main.listar_clientes({"id_cliente": 1, "rol": "ADMIN"})

        query = consultar.call_args.args[0]
        self.assertNotIn("WHERE id_cliente", query)
        self.assertEqual(len(consultar.call_args.args), 1)

    def test_order_creation_rejects_another_clients_account(self):
        def consultar(query, params=None):
            if "FROM Instrumento_Financiero" in query:
                return [{"id_instrumento": 3}]
            if "FROM Cuenta_Inversion" in query:
                return [{"id_cuenta": 12, "id_cliente": 8, "estado": "A"}]
            self.fail(f"Unexpected query: {query}")

        order = main.NuevaOrden(
            id_cuenta=12,
            ticker="ABC",
            tipo_orden="COMPRA",
            cantidad=1,
            precio_limite=10,
        )
        with patch.object(main, "consultar", side_effect=consultar), patch.object(
            main, "obtener_conexion"
        ) as obtener_conexion:
            with self.assertRaises(HTTPException) as error:
                main.colocar_orden(order, {"id_cliente": 7, "rol": "CLIENTE"})

        self.assertEqual(error.exception.status_code, 403)
        obtener_conexion.assert_not_called()

    def test_order_read_rejects_another_clients_order(self):
        order = {"id_orden": 4, "id_cuenta": 12, "propietario_id_cliente": 8}
        with patch.object(main, "consultar", return_value=[order]) as consultar:
            with self.assertRaises(HTTPException) as error:
                main.obtener_orden(4, {"id_cliente": 7, "rol": "CLIENTE"})

        self.assertEqual(error.exception.status_code, 403)
        consultar.assert_called_once()

    def test_admin_order_read_does_not_expose_internal_owner_field(self):
        order = {"id_orden": 4, "id_cuenta": 12, "propietario_id_cliente": 8}
        with patch.object(main, "consultar", side_effect=[[order], []]):
            result = main.obtener_orden(4, {"id_cliente": 1, "rol": "ADMIN"})

        self.assertNotIn("propietario_id_cliente", result)
        self.assertEqual(result["transacciones"], [])

    def test_credential_hash_route_is_removed(self):
        paths = {route.path for route in main.app.routes}
        self.assertNotIn("/admin/cuentas/credenciales", paths)

    def test_cors_rejects_wildcard_and_accepts_explicit_origins(self):
        with patch.dict(os.environ, {"BROKERHUB_CORS_ORIGINS": "https://app.example"}):
            self.assertEqual(main._cors_origins(), ["https://app.example"])

        with patch.dict(os.environ, {"BROKERHUB_CORS_ORIGINS": "*"}):
            with self.assertRaisesRegex(RuntimeError, "without paths or wildcards"):
                main._cors_origins()

    def test_authentication_fails_without_a_configured_secret(self):
        environment = os.environ.copy()
        environment.pop("JWT_SECRET_KEY", None)
        result = subprocess.run(
            [sys.executable, "-c", "import auth"],
            cwd=os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)),
            env=environment,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("JWT_SECRET_KEY must be configured", result.stderr)


if __name__ == "__main__":
    unittest.main()
