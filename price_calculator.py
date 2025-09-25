#!/usr/bin/env python3

"""
Ferramenta de cálculo de preço ideal de venda considerando custo, taxas de plataforma
e margem desejada.

Uso básico (exemplos):
  python price_calculator.py --cost 50 --platform shopee --margin 20
  python price_calculator.py --cost 80 --shipping 12 --percent-fee 15 --fixed-fee 5 --margin 10 --margin-on price

Saídas:
  - Preço ideal de venda para atingir a margem
  - Preço de empate (break-even)
  - Resumo de custos, taxas, lucro e margens
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional


PLATFORMS_FILE = Path(__file__).with_name("platforms.json")


@dataclass
class FeeProfile:
    percent_fee_over_price: float = 0.0  # Ex.: 0.15 para 15%
    fixed_fee: float = 0.0  # Em moeda

    @staticmethod
    def from_dict(data: Dict) -> "FeeProfile":
        return FeeProfile(
            percent_fee_over_price=float(data.get("percent_fee", 0.0)),
            fixed_fee=float(data.get("fixed_fee", 0.0)),
        )


@dataclass
class InputData:
    product_cost: float
    shipping_cost: float
    other_costs: float
    fee_profile: FeeProfile
    desired_margin_percent: float
    margin_over: str  # "price" ou "cost"
    discount_percent_over_price: float
    round_to: Optional[float]


@dataclass
class Result:
    ideal_price: float
    break_even_price: float
    total_costs_excluding_fees: float
    percent_fee_value: float
    fixed_fee_value: float
    total_fees_at_ideal: float
    profit_at_ideal: float
    margin_over_price_at_ideal: float
    margin_over_cost_at_ideal: float


def load_platforms(path: Path) -> Dict[str, FeeProfile]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    platforms: Dict[str, FeeProfile] = {}
    for key, value in raw.items():
        platforms[key.lower()] = FeeProfile.from_dict(value or {})
    return platforms


def compute_prices(data: InputData) -> Result:
    cost_base = data.product_cost + data.shipping_cost + data.other_costs
    r = data.fee_profile.percent_fee_over_price
    f = data.fee_profile.fixed_fee

    # Desconto aplicado sobre o preço (ex.: cupom, campanha).
    # Este desconto reduz a receita efetiva: receita = P * (1 - d)
    # Para manter a fórmula consistente, incorporamos d na parte percentual.
    d = data.discount_percent_over_price
    effective_r = r + d  # ambos incidem sobre P

    if effective_r >= 1.0:
        raise ValueError(
            "Soma de taxa percentual + desconto é >= 100%. Ajuste os valores."
        )

    # Preço de empate (lucro = 0): P*(1 - r - d) = C + f
    break_even = (cost_base + f) / (1.0 - effective_r)

    # Preço ideal conforme margem
    m = data.desired_margin_percent
    if data.margin_over == "price":
        # P - C - rP - f = m * P  => P * (1 - r - d - m) = C + f
        denom = 1.0 - effective_r - m
        if denom <= 0:
            raise ValueError(
                "Denominador <= 0. Reduza a margem desejada, taxa ou desconto."
            )
        ideal = (cost_base + f) / denom
    else:  # margin_over == "cost"
        # P - C - rP - f = m * C  => P * (1 - r - d) = C * (1 + m) + f
        denom = 1.0 - effective_r
        if denom <= 0:
            raise ValueError(
                "Denominador <= 0. Reduza a taxa percentual ou desconto."
            )
        ideal = (cost_base * (1.0 + m) + f) / denom

    # Arredondamento de conveniência
    if data.round_to and data.round_to > 0:
        step = data.round_to
        ideal = math.ceil(ideal / step) * step
        break_even = math.ceil(break_even / step) * step

    # Detalhamento no preço ideal
    percent_fee_value = ideal * r
    discount_value = ideal * d
    fixed_fee_value = f
    total_fees_at_ideal = percent_fee_value + fixed_fee_value + discount_value
    profit_at_ideal = ideal - cost_base - total_fees_at_ideal
    margin_over_price_at_ideal = profit_at_ideal / ideal if ideal > 0 else 0.0
    margin_over_cost_at_ideal = (
        profit_at_ideal / cost_base if cost_base > 0 else float("inf")
    )

    return Result(
        ideal_price=ideal,
        break_even_price=break_even,
        total_costs_excluding_fees=cost_base,
        percent_fee_value=percent_fee_value,
        fixed_fee_value=fixed_fee_value,
        total_fees_at_ideal=total_fees_at_ideal,
        profit_at_ideal=profit_at_ideal,
        margin_over_price_at_ideal=margin_over_price_at_ideal,
        margin_over_cost_at_ideal=margin_over_cost_at_ideal,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calculadora de preço ideal de venda com taxas e margens.",
    )

    parser.add_argument("--cost", type=float, required=False, help="Custo do produto")
    parser.add_argument(
        "--shipping", type=float, default=0.0, help="Custo de frete pago pelo vendedor"
    )
    parser.add_argument(
        "--other",
        type=float,
        default=0.0,
        help="Outros custos (embalagem, imposto fixo etc.)",
    )

    # Taxas por plataforma (presets) ou definidas manualmente
    parser.add_argument(
        "--platform",
        type=str,
        default=None,
        help="Nome da plataforma (ex.: shopee, mercado_livre, amazon_br)",
    )
    parser.add_argument(
        "--percent-fee",
        type=float,
        default=None,
        help="Taxa percentual sobre o preço (ex.: 15 para 15 por cento)",
    )
    parser.add_argument(
        "--fixed-fee",
        type=float,
        default=None,
        help="Taxa fixa por pedido (em moeda)",
    )

    parser.add_argument(
        "--margin",
        type=float,
        default=10.0,
        help="Margem desejada (em por cento) sobre o preço OU custo",
    )
    parser.add_argument(
        "--margin-on",
        choices=["price", "cost"],
        default="price",
        help="Base da margem desejada (price=sobre preço, cost=sobre custo)",
    )

    parser.add_argument(
        "--discount",
        type=float,
        default=0.0,
        help="Desconto/Promoção sobre o preço em por cento (ex.: 5 para 5 por cento)",
    )
    parser.add_argument(
        "--round-to",
        type=float,
        default=None,
        help="Arredondar para múltiplos (ex.: 0.10, 0.50, 1, 5)",
    )

    parser.add_argument(
        "--show-platforms",
        action="store_true",
        help="Listar plataformas disponíveis no arquivo platforms.json",
    )

    return parser.parse_args()


def resolve_fee_profile(args: argparse.Namespace, platforms_map: Dict[str, FeeProfile]) -> FeeProfile:
    profile = FeeProfile()

    if args.platform:
        key = args.platform.strip().lower()
        if key not in platforms_map:
            available = ", ".join(sorted(platforms_map.keys())) or "<nenhuma>"
            raise SystemExit(
                f"Plataforma '{args.platform}' não encontrada. Disponíveis: {available}"
            )
        profile = platforms_map[key]

    # Permitir sobrescrever via CLI
    if args.percent_fee is not None:
        profile.percent_fee_over_price = float(args.percent_fee) / 100.0
    if args.fixed_fee is not None:
        profile.fixed_fee = float(args.fixed_fee)

    return profile


def format_currency(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def main() -> None:
    args = parse_args()
    platforms = load_platforms(PLATFORMS_FILE)

    if args.show_platforms:
        if not platforms:
            print("Nenhuma plataforma cadastrada em platforms.json.")
            return
        print("Plataformas disponíveis:")
        for name, p in sorted(platforms.items()):
            print(
                f"  - {name}: {p.percent_fee_over_price*100:.2f}% + {format_currency(p.fixed_fee)}"
            )
        return

    if args.cost is None:
        raise SystemExit("Erro: --cost é obrigatório quando não usando --show-platforms")

    fee_profile = resolve_fee_profile(args, platforms)

    input_data = InputData(
        product_cost=float(args.cost),
        shipping_cost=float(args.shipping or 0.0),
        other_costs=float(args.other or 0.0),
        fee_profile=fee_profile,
        desired_margin_percent=float(args.margin) / 100.0,
        margin_over=str(args.margin_on),
        discount_percent_over_price=float(args.discount) / 100.0,
        round_to=float(args.round_to) if args.round_to else None,
    )

    try:
        result = compute_prices(input_data)
    except ValueError as e:
        raise SystemExit(str(e))

    # Exibição do resumo
    print("\n==== Cálculo de Preço ====")
    print(f"Custo do produto:           {format_currency(input_data.product_cost)}")
    print(f"Frete (vendedor):           {format_currency(input_data.shipping_cost)}")
    print(f"Outros custos:              {format_currency(input_data.other_costs)}")
    print(
        f"Taxa percentual:            {fee_profile.percent_fee_over_price*100:.2f}%"
    )
    print(f"Taxa fixa:                  {format_currency(fee_profile.fixed_fee)}")
    if input_data.discount_percent_over_price > 0:
        print(
            f"Desconto aplicado:          {input_data.discount_percent_over_price*100:.2f}%"
        )
    print(
        f"Margem desejada ({input_data.margin_over}): {input_data.desired_margin_percent*100:.2f}%"
    )
    if input_data.round_to:
        print(f"Arredondamento:             múltiplos de {input_data.round_to}")

    print("\n-- Resultados --")
    print(f"Preço de empate:            {format_currency(result.break_even_price)}")
    print(f"Preço ideal (margem alvo):  {format_currency(result.ideal_price)}")

    print("\n-- Detalhamento no preço ideal --")
    print(
        f"Custos (sem taxas):         {format_currency(result.total_costs_excluding_fees)}"
    )
    print(f"Taxa percentual:            {format_currency(result.percent_fee_value)}")
    print(f"Taxa fixa:                  {format_currency(result.fixed_fee_value)}")
    if input_data.discount_percent_over_price > 0:
        discount_value = result.ideal_price * input_data.discount_percent_over_price
        print(f"Desconto:                   {format_currency(discount_value)}")
    print(f"Total taxas/descontos:      {format_currency(result.total_fees_at_ideal)}")
    print(f"Lucro estimado:             {format_currency(result.profit_at_ideal)}")
    print(
        f"Margem sobre preço:         {result.margin_over_price_at_ideal*100:.2f}%"
    )
    print(
        f"Margem sobre custo:         {result.margin_over_cost_at_ideal*100:.2f}%"
    )


if __name__ == "__main__":
    main()



