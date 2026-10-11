"""Testes do ParkingControl: execute com python -m unittest discover -s tests -v."""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from app import calcular_cobranca, create_app


class TestesParkingControl(unittest.TestCase):
    """Cada teste usa um banco temporário, sem alterar o parking.db real."""

    def setUp(self):
        self.pasta_temporaria = tempfile.TemporaryDirectory()
        caminho_banco = Path(self.pasta_temporaria.name) / "teste.db"

        self.app = create_app({
            "TESTING": True,
            "DATABASE": str(caminho_banco),
            "SECRET_KEY": "chave-de-teste",
        })

        with self.app.app_context():
            self.app.init_db()

        self.cliente = self.app.test_client()

    def tearDown(self):
        self.pasta_temporaria.cleanup()

    def cadastrar_dados_basicos(self):
        """Prepara um veículo e uma vaga para os testes."""
        self.cliente.post("/veiculos/novo", data={
            "placa": "ABC1D23", "modelo": "Civic"
        })
        self.cliente.post("/vagas/nova", data={"numero": "A01"})

    def registrar_entrada(self, veiculo_id=1, vaga_id=1):
        return self.cliente.post("/entrada", data={
            "veiculo_id": str(veiculo_id),
            "vaga_id": str(vaga_id),
        })

    def contar_registros(self, tabela, condicao="1=1"):
        """Conta registros nas tabelas usadas pelos testes."""
        tabelas = {"veiculos", "vagas", "permanencias"}
        if tabela not in tabelas:
            raise ValueError("Tabela não permitida no teste")

        with self.app.app_context():
            resultado = self.app.get_db().execute(
                f"SELECT COUNT(*) AS total FROM {tabela} WHERE {condicao}"
            ).fetchone()
            return resultado["total"]

    def test_crud_vehicle(self):
        """Cadastrar, consultar, editar e excluir um veículo."""
        self.cadastrar_dados_basicos()
        self.assertIn(b"ABC1D23", self.cliente.get("/veiculos").data)

        self.cliente.post("/veiculos/1/editar", data={
            "placa": "ABC1D23", "modelo": "Corolla"
        })
        self.assertIn(b"Corolla", self.cliente.get("/veiculos").data)

        self.cliente.post("/veiculos/1/excluir")
        self.assertEqual(self.contar_registros("veiculos"), 0)

    def test_entry_exit_history(self):
        """Registrar entrada, saída e manter o histórico."""
        self.cadastrar_dados_basicos()
        self.registrar_entrada()
        self.assertIn(b"ABC1D23", self.cliente.get("/").data)

        self.cliente.post("/saida/1")
        self.assertIn(b"5,00", self.cliente.get("/historico").data)
        self.assertEqual(self.contar_registros("permanencias"), 1)
        self.assertEqual(
            self.contar_registros("permanencias", "saida IS NULL"), 0
        )

    def test_prevents_double_entry(self):
        """O mesmo veículo não pode entrar duas vezes sem sair."""
        self.cadastrar_dados_basicos()
        self.registrar_entrada()
        self.registrar_entrada()
        self.assertEqual(self.contar_registros("permanencias"), 1)

    def test_invalid_plate(self):
        """O sistema rejeita uma placa inválida."""
        self.cliente.post("/veiculos/novo", data={
            "placa": "123", "modelo": "Civic"
        })
        self.assertEqual(self.contar_registros("veiculos"), 0)

    def test_keep_history_on_delete(self):
        """Não é permitido excluir veículo que possui histórico."""
        self.cadastrar_dados_basicos()
        self.registrar_entrada()
        self.cliente.post("/saida/1")
        self.cliente.post("/veiculos/1/excluir")
        self.assertEqual(self.contar_registros("veiculos"), 1)
        self.assertEqual(self.contar_registros("permanencias"), 1)

    def test_prevents_two_vehicles_in_same_space(self):
        """Dois veículos não podem ocupar a mesma vaga ao mesmo tempo."""
        self.cadastrar_dados_basicos()
        self.cliente.post("/veiculos/novo", data={
            "placa": "DEF4G56", "modelo": "Argo"
        })
        self.registrar_entrada(veiculo_id=1, vaga_id=1)
        self.registrar_entrada(veiculo_id=2, vaga_id=1)

        self.assertEqual(
            self.contar_registros("permanencias", "vaga_id=1 AND saida IS NULL"),
            1,
        )

    def test_charge_for_different_durations(self):
        """Confere as faixas de cobrança e o arredondamento das horas."""
        entrada = datetime(2026, 1, 2, 10, 0)
        cenarios = [
            ("30 minutos", timedelta(minutes=30), 500),
            ("1 hora exata", timedelta(hours=1), 500),
            ("1 hora e 1 minuto", timedelta(hours=1, minutes=1), 1000),
            ("2 horas exatas", timedelta(hours=2), 1000),
            ("2 horas e 30 minutos", timedelta(hours=2, minutes=30), 1500),
            ("1 hora e 1 microssegundo", timedelta(hours=1, microseconds=1), 1000),
        ]

        for descricao, duracao, valor_esperado in cenarios:
            with self.subTest(tempo=descricao):
                _, valor_calculado = calcular_cobranca(
                    entrada, entrada + duracao
                )
                self.assertEqual(valor_calculado, valor_esperado)


if __name__ == "__main__":
    unittest.main()
