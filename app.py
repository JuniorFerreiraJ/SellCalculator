#!/usr/bin/env python3
"""
Aplicação Web para Cálculo de Preço Ideal de Venda
Interface web moderna para calcular preços considerando custos e taxas de plataformas.
"""

from flask import Flask, render_template, request, jsonify
import json
import math
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, Optional

app = Flask(__name__)

PLATFORMS_FILE = Path(__file__).with_name("platforms.json")


@dataclass
class FeeProfile:
    percent_fee_over_price: float = 0.0
    fixed_fee: float = 0.0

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
    margin_over: str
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

    # Desconto aplicado sobre o preço
    d = data.discount_percent_over_price
    effective_r = r + d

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


@app.route('/')
def index():
    platforms = load_platforms(PLATFORMS_FILE)
    return render_template('index.html', platforms=platforms)


@app.route('/api/calculate', methods=['POST'])
def calculate():
    try:
        data = request.get_json()
        
        # Carregar plataformas
        platforms = load_platforms(PLATFORMS_FILE)
        
        # Resolver perfil de taxas
        fee_profile = FeeProfile()
        
        if data.get('platform') and data['platform'] in platforms:
            fee_profile = platforms[data['platform']]
        
        # Permitir sobrescrever via dados
        if data.get('percent_fee') is not None:
            fee_profile.percent_fee_over_price = float(data['percent_fee']) / 100.0
        if data.get('fixed_fee') is not None:
            fee_profile.fixed_fee = float(data['fixed_fee'])
        
        # Criar dados de entrada
        input_data = InputData(
            product_cost=float(data.get('product_cost', 0)),
            shipping_cost=float(data.get('shipping_cost', 0)),
            other_costs=float(data.get('other_costs', 0)),
            fee_profile=fee_profile,
            desired_margin_percent=float(data.get('desired_margin', 10)) / 100.0,
            margin_over=data.get('margin_on', 'price'),
            discount_percent_over_price=float(data.get('discount', 0)) / 100.0,
            round_to=float(data.get('round_to')) if data.get('round_to') else None,
        )
        
        # Calcular preços
        result = compute_prices(input_data)
        
        # Preparar resposta
        response = {
            'success': True,
            'result': {
                'ideal_price': result.ideal_price,
                'break_even_price': result.break_even_price,
                'total_costs_excluding_fees': result.total_costs_excluding_fees,
                'percent_fee_value': result.percent_fee_value,
                'fixed_fee_value': result.fixed_fee_value,
                'total_fees_at_ideal': result.total_fees_at_ideal,
                'profit_at_ideal': result.profit_at_ideal,
                'margin_over_price_at_ideal': result.margin_over_price_at_ideal,
                'margin_over_cost_at_ideal': result.margin_over_cost_at_ideal,
            },
            'input_summary': {
                'product_cost': input_data.product_cost,
                'shipping_cost': input_data.shipping_cost,
                'other_costs': input_data.other_costs,
                'percent_fee': fee_profile.percent_fee_over_price * 100,
                'fixed_fee': fee_profile.fixed_fee,
                'desired_margin': input_data.desired_margin_percent * 100,
                'margin_on': input_data.margin_over,
                'discount': input_data.discount_percent_over_price * 100,
                'round_to': input_data.round_to,
            }
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400


@app.route('/api/platforms')
def get_platforms():
    platforms = load_platforms(PLATFORMS_FILE)
    platforms_data = {}
    for name, profile in platforms.items():
        platforms_data[name] = {
            'percent_fee': profile.percent_fee_over_price * 100,
            'fixed_fee': profile.fixed_fee
        }
    return jsonify(platforms_data)


@app.route('/api/calculate-venda', methods=['POST'])
def calculate_venda():
    """
    Calcula o preço de venda usando a fórmula específica:
    - Custo Base = Preço do Produto
    - Custo dos Impostos = Custo Base × %ICMS
    - Custo do Frete = Custo Base × %FRETE
    - Custo Fixo de Embalagem = Valor fixo por unidade
    - Custo Total = Custo Base + Custo dos Impostos + Custo do Frete + Custo Fixo de Embalagem
    - Fator de Venda = 1 - %Margem de Lucro
    - Valor de Venda = Custo Total / Fator de Venda
    """
    try:
        data = request.get_json()
        
        # Validar dados obrigatórios
        produto_custo = float(data.get('produto_custo', 0))
        icms_percent = float(data.get('icms_percent', 0)) / 100.0  # Converter para decimal
        frete_percent = float(data.get('frete_percent', 0)) / 100.0  # Converter para decimal
        embalagem_custo = float(data.get('embalagem_custo', 0))
        margem_percent = float(data.get('margem_percent', 0)) / 100.0  # Converter para decimal
        
        if produto_custo <= 0:
            raise ValueError("Preço do produto deve ser maior que zero")
        
        if margem_percent >= 1.0:
            raise ValueError("Margem de lucro deve ser menor que 100%")
        
        # Cálculo do Custo Total
        custo_base = produto_custo
        custo_impostos = custo_base * icms_percent
        custo_frete = custo_base * frete_percent
        custo_total_sem_margem = custo_base + custo_impostos + custo_frete + embalagem_custo
        
        # Cálculo do Fator de Venda
        fator_venda = 1.0 - margem_percent
        
        if fator_venda <= 0:
            raise ValueError("Margem de lucro muito alta. Reduza o percentual.")
        
        # Cálculo do Valor de Venda
        valor_venda = custo_total_sem_margem / fator_venda
        
        # Arredondar para duas casas decimais
        valor_venda = round(valor_venda, 2)
        custo_total_sem_margem = round(custo_total_sem_margem, 2)
        custo_impostos = round(custo_impostos, 2)
        custo_frete = round(custo_frete, 2)
        
        # Calcular lucro real
        lucro_real = valor_venda - custo_total_sem_margem
        margem_real = (lucro_real / valor_venda) * 100 if valor_venda > 0 else 0
        
        response = {
            'success': True,
            'result': {
                'custo_base': custo_base,
                'custo_impostos': custo_impostos,
                'custo_frete': custo_frete,
                'embalagem_custo': embalagem_custo,
                'custo_total_sem_margem': custo_total_sem_margem,
                'fator_venda': round(fator_venda, 4),
                'valor_venda': valor_venda,
                'lucro_real': round(lucro_real, 2),
                'margem_real': round(margem_real, 2)
            },
            'input_summary': {
                'produto_custo': produto_custo,
                'icms_percent': icms_percent * 100,
                'frete_percent': frete_percent * 100,
                'embalagem_custo': embalagem_custo,
                'margem_percent': margem_percent * 100
            }
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
