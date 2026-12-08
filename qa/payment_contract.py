"""Contrato ficticio de pasarela para la Actividad 5 de Ingeniería de Software.

No usa Webpay, credenciales, tarjetas, red ni dinero. No se expone en Django.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class DemoOrder:
    order_id: str
    amount_clp: int


def verify_payment(order, transaction_token, gateway):
    """La respuesta proviene de un adaptador consultado por servidor, no del navegador."""
    if not isinstance(transaction_token, str) or not transaction_token:
        return False
    response = gateway.commit(transaction_token)
    return (
        isinstance(response, dict)
        and response.get("order_id") == order.order_id
        and type(response.get("amount")) is int
        and response["amount"] == order.amount_clp
        and response.get("currency") == "CLP"
        and response.get("status") == "AUTHORIZED"
        and type(response.get("response_code")) is int
        and response["response_code"] == 0
        and isinstance(response.get("authorization_code"), str)
        and bool(response["authorization_code"])
    )
