# Calculadora de Preço Ideal de Venda

Ferramenta para calcular o preço ideal de venda de produtos considerando:
- Custo do produto
- Custos de frete e outros
- Taxas das plataformas de venda
- Margem desejada
- Descontos/promoções

## Como usar

### Exemplos básicos

```bash
# Usando plataforma pré-configurada (Shopee)
python price_calculator.py --cost 50 --platform shopee --margin 20

# Definindo taxas manualmente
python price_calculator.py --cost 80 --shipping 12 --percent-fee 15 --fixed-fee 5 --margin 10

# Margem sobre o custo (não sobre o preço)
python price_calculator.py --cost 100 --platform mercado_livre --margin 30 --margin-on cost

# Com desconto e arredondamento
python price_calculator.py --cost 60 --platform amazon_br --margin 15 --discount 5 --round-to 0.50
```

### Parâmetros disponíveis

- `--cost`: Custo do produto (obrigatório)
- `--shipping`: Custo de frete pago pelo vendedor (padrão: 0)
- `--other`: Outros custos como embalagem (padrão: 0)
- `--platform`: Nome da plataforma pré-configurada
- `--percent-fee`: Taxa percentual sobre o preço (ex: 15 para 15%)
- `--fixed-fee`: Taxa fixa por pedido
- `--margin`: Margem desejada em % (padrão: 10)
- `--margin-on`: Base da margem - "price" ou "cost" (padrão: price)
- `--discount`: Desconto/promoção sobre o preço em % (padrão: 0)
- `--round-to`: Arredondar para múltiplos (ex: 0.50, 1, 5)
- `--show-platforms`: Listar plataformas disponíveis

### Plataformas pré-configuradas

```bash
python price_calculator.py --show-platforms
```

Plataformas incluídas:
- **shopee**: 14% + R$ 0,00
- **mercado_livre**: 16,5% + R$ 0,00
- **amazon_br**: 15% + R$ 0,00
- **magalu**: 16% + R$ 0,00
- **olx**: 10% + R$ 0,00

### Personalizando plataformas

Edite o arquivo `platforms.json` para adicionar ou modificar plataformas:

```json
{
  "minha_plataforma": {
    "percent_fee": 0.12,
    "fixed_fee": 2.50
  }
}
```

## Saídas do programa

O programa mostra:
- **Preço de empate**: Preço mínimo para não ter prejuízo
- **Preço ideal**: Preço para atingir a margem desejada
- Detalhamento completo de custos, taxas e lucros
- Margens calculadas sobre preço e custo

## Requisitos

- Python 3.7 ou superior
- Não requer dependências externas (usa apenas bibliotecas padrão)
