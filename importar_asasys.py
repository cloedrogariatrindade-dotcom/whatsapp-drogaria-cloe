#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Importador de catálogo ASASYS -> catalogo_produtos.json

Recursos:
- Leitura de CSV, XLSX e XLS
- Detecção automática de colunas
- Mapeamento manual opcional
- Normalização de preço
- Categorização automática
- Backup do catálogo anterior
- Relatório de importação
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import unicodedata
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

try:
    import pandas as pd
except ImportError:
    pd = None  # pandas não disponível no ambiente de deploy

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CATALOGO_PADRAO_PATH = os.path.join(BASE_DIR, "catalogo_produtos.json")
CONFIG_PADRAO_PATH = os.path.join(BASE_DIR, "config_asasys.json")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
RELATORIO_PADRAO_PATH = os.path.join(BASE_DIR, "relatorio_importacao_asasys.json")
ULTIMO_UPLOAD_PATH = os.path.join(BASE_DIR, "ultimo_upload_asasys.json")

CAMPO_ALIASES = {
    "codigo": [
        "codigo", "código", "cod", "sku", "referencia", "referência", "id", "produto_id", "cod_produto"
    ],
    "nome": [
        "nome", "produto", "descricao_curta", "descrição curta", "titulo", "título", "nome_produto"
    ],
    "descricao": [
        "descricao", "descrição", "detalhes", "observacao", "observação", "info", "informacoes", "informações"
    ],
    "preco": [
        "preco", "preço", "valor", "price", "vlr", "preco_venda", "valor_venda", "preco_final"
    ],
    "categoria": [
        "categoria", "grupo", "departamento", "secao", "seção", "linha", "tipo"
    ],
    "estoque": [
        "estoque", "qtd", "quantidade", "saldo", "saldo_estoque", "qtde", "quant"
    ],
    "imagem_url": ["imagem", "imagem_url", "foto", "url_imagem", "url_foto"],
}

DEFAULT_CONFIG: Dict[str, Any] = {
    "column_mapping": {
        "codigo": None,
        "nome": None,
        "descricao": None,
        "preco": None,
        "categoria": None,
        "estoque": None,
        "imagem_url": None,
    },
    "categorization_rules": {
        "medicamentos": {
            "nome": "Medicamentos",
            "descricao": "Remédios e tratamentos em geral",
            "keywords": ["dipirona", "paracetamol", "ibuprofeno", "amoxicilina", "xarope", "mg"],
        },
        "higiene": {
            "nome": "Higiene",
            "descricao": "Produtos de higiene pessoal",
            "keywords": ["sabonete", "shampoo", "escova", "creme dental", "antisseptico", "antisséptico"],
        },
        "infantil": {
            "nome": "Infantil",
            "descricao": "Itens para bebês e crianças",
            "keywords": ["fralda", "infantil", "bebê", "bebe", "mamadeira", "lenço umedecido"],
        },
        "vitaminas": {
            "nome": "Vitaminas e Suplementos",
            "descricao": "Vitaminas e complementos nutricionais",
            "keywords": ["vitamina", "suplemento", "omega", "colageno", "colágeno", "zinco"],
        },
        "geral": {
            "nome": "Geral",
            "descricao": "Produtos sem categoria específica",
            "keywords": [],
        },
    },
    "filters": {
        "only_in_stock": True,
        "min_stock": 1,
    },
    "defaults": {
        "currency": "BRL",
    },
}


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.split())


def slugify(value: Any) -> str:
    text = normalize_text(value)
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text or "categoria"


def parse_price(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)

    raw = str(value).strip()
    if not raw:
        return None

    raw = raw.replace("R$", "").replace("r$", "")
    raw = raw.replace(" ", "")

    # Casos como 1.234,56
    if "," in raw and "." in raw:
        raw = raw.replace(".", "").replace(",", ".")
    # Casos como 10,99
    elif "," in raw:
        raw = raw.replace(",", ".")

    raw = re.sub(r"[^0-9.\-]", "", raw)

    try:
        return float(raw)
    except ValueError:
        return None


def parse_stock(value: Any) -> float:
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)

    raw = str(value).strip().replace(",", ".")
    raw = re.sub(r"[^0-9.\-]", "", raw)
    try:
        return float(raw)
    except ValueError:
        return 0.0


def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    path = config_path or CONFIG_PADRAO_PATH

    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        merge_dict(config, loaded)

    return config


def merge_dict(base: Dict[str, Any], override: Dict[str, Any]) -> None:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge_dict(base[key], value)
        else:
            base[key] = value


def read_input_file(input_file: str) -> pd.DataFrame:
    ext = os.path.splitext(input_file)[1].lower()

    if ext == ".csv":
        try:
            return pd.read_csv(input_file, dtype=str, encoding="utf-8")
        except UnicodeDecodeError:
            return pd.read_csv(input_file, dtype=str, encoding="latin1")

    if ext in {".xlsx", ".xls"}:
        return pd.read_excel(input_file, dtype=str)

    raise ValueError(f"Formato não suportado: {ext}. Use CSV, XLSX ou XLS.")


def detect_columns(df: pd.DataFrame, manual_mapping: Optional[Dict[str, str]] = None) -> Dict[str, Optional[str]]:
    normalized_columns = {normalize_text(col): col for col in df.columns}

    mapping: Dict[str, Optional[str]] = {
        "codigo": None,
        "nome": None,
        "descricao": None,
        "preco": None,
        "categoria": None,
        "estoque": None,
        "imagem_url": None,
    }

    if manual_mapping:
        for field, source_col in manual_mapping.items():
            if source_col and source_col in df.columns and field in mapping:
                mapping[field] = source_col

    for target_field, aliases in CAMPO_ALIASES.items():
        if mapping.get(target_field):
            continue

        for alias in aliases:
            col = normalized_columns.get(normalize_text(alias))
            if col:
                mapping[target_field] = col
                break

    return mapping


def choose_category(raw_category: Any, product_text: str, rules: Dict[str, Any]) -> str:
    if raw_category is not None and str(raw_category).strip():
        return slugify(raw_category)

    normalized_product = normalize_text(product_text)
    for cat_id, rule in rules.items():
        for kw in rule.get("keywords", []):
            if normalize_text(kw) and normalize_text(kw) in normalized_product:
                return slugify(cat_id)

    return "geral"


def build_categories_map(products: List[Dict[str, Any]], rules: Dict[str, Any]) -> List[Dict[str, str]]:
    used_ids = []
    for product in products:
        cat = product.get("categoria", "geral")
        if cat not in used_ids:
            used_ids.append(cat)

    categories = []
    for cat_id in used_ids:
        rule = rules.get(cat_id, {})
        categories.append(
            {
                "id": cat_id,
                "nome": rule.get("nome") or cat_id.replace("_", " ").title(),
                "descricao": rule.get("descricao", ""),
            }
        )

    return categories


def backup_catalog(catalog_path: str) -> Optional[str]:
    if not os.path.exists(catalog_path):
        return None

    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(BACKUP_DIR, f"catalogo_produtos_{timestamp}.json")
    shutil.copy2(catalog_path, backup_path)
    return backup_path


def _interactive_fill_mapping(df: pd.DataFrame, mapping: Dict[str, Optional[str]]) -> Dict[str, Optional[str]]:
    print("\nColunas disponíveis no arquivo:")
    for i, col in enumerate(df.columns, start=1):
        print(f"  {i}. {col}")

    required = ["nome", "preco"]
    optional = ["codigo", "descricao", "categoria", "estoque", "imagem_url"]

    print("\nInforme o NÚMERO da coluna para cada campo (ou Enter para pular opcionais):")

    for field in required + optional:
        if mapping.get(field):
            continue

        prompt = f"Campo '{field}'"
        while True:
            value = input(f"{prompt}: ").strip()
            if not value:
                if field in required:
                    print("Esse campo é obrigatório.")
                    continue
                break
            if not value.isdigit():
                print("Digite apenas o número da coluna.")
                continue
            idx = int(value) - 1
            if not (0 <= idx < len(df.columns)):
                print("Número fora da faixa.")
                continue
            mapping[field] = df.columns[idx]
            break

    return mapping


def import_asasys_file(
    input_file: str,
    output_catalog: Optional[str] = None,
    config_path: Optional[str] = None,
    manual_mapping: Optional[Dict[str, str]] = None,
    report_path: Optional[str] = None,
    interactive_mapping: bool = False,
) -> Dict[str, Any]:
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"Arquivo não encontrado: {input_file}")

    config = load_config(config_path)
    df = read_input_file(input_file)
    df = df.fillna("")

    config_mapping = config.get("column_mapping", {})
    mapping = detect_columns(df, manual_mapping={**config_mapping, **(manual_mapping or {})})

    if interactive_mapping and (not mapping.get("nome") or not mapping.get("preco")):
        mapping = _interactive_fill_mapping(df, mapping)

    if not mapping.get("nome") or not mapping.get("preco"):
        raise ValueError(
            "Não foi possível identificar colunas obrigatórias ('nome' e 'preco'). "
            "Ajuste config_asasys.json em 'column_mapping' ou use mapeamento manual."
        )

    filters = config.get("filters", {})
    only_in_stock = bool(filters.get("only_in_stock", False))
    min_stock = float(filters.get("min_stock", 0) or 0)

    rules = config.get("categorization_rules", {})
    if "geral" not in rules:
        rules["geral"] = {
            "nome": "Geral",
            "descricao": "Produtos sem categoria específica",
            "keywords": [],
        }

    produtos: List[Dict[str, Any]] = []
    erros: List[Dict[str, Any]] = []
    ignorados_sem_estoque = 0

    for idx, row in df.iterrows():
        nome = str(row.get(mapping["nome"], "")).strip() if mapping.get("nome") else ""
        preco = parse_price(row.get(mapping["preco"], "")) if mapping.get("preco") else None

        if not nome:
            erros.append({"linha": int(idx) + 2, "erro": "Nome vazio"})
            continue

        if preco is None:
            erros.append({"linha": int(idx) + 2, "erro": f"Preço inválido: {row.get(mapping['preco'], '')}"})
            continue

        estoque = parse_stock(row.get(mapping["estoque"], "0")) if mapping.get("estoque") else 0.0
        if only_in_stock and estoque < min_stock:
            ignorados_sem_estoque += 1
            continue

        codigo = str(row.get(mapping["codigo"], "")).strip() if mapping.get("codigo") else ""
        descricao = str(row.get(mapping["descricao"], "")).strip() if mapping.get("descricao") else ""
        categoria_raw = row.get(mapping["categoria"], "") if mapping.get("categoria") else ""
        imagem_url = str(row.get(mapping["imagem_url"], "")).strip() if mapping.get("imagem_url") else ""

        categoria_id = choose_category(categoria_raw, f"{nome} {descricao}", rules)
        produto_id = slugify(codigo) if codigo else f"prod_{len(produtos) + 1:05d}"

        produto = {
            "id": produto_id,
            "categoria": categoria_id,
            "nome": nome,
            "descricao": descricao or "Sem descrição",
            "preco": round(float(preco), 2),
            "codigo": codigo or None,
            "estoque": estoque,
        }

        if imagem_url:
            produto["imagem_url"] = imagem_url

        produtos.append(produto)

    categorias = build_categories_map(produtos, rules)

    catalogo = {
        "moeda": config.get("defaults", {}).get("currency", "BRL"),
        "categorias": categorias,
        "produtos": produtos,
        "metadata": {
            "origem": "ASASYS",
            "arquivo_origem": os.path.basename(input_file),
            "importado_em": datetime.now().isoformat(),
        },
    }

    output_path = output_catalog or CATALOGO_PADRAO_PATH
    backup_path = backup_catalog(output_path)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=2)

    with open(ULTIMO_UPLOAD_PATH, "w", encoding="utf-8") as f:
        json.dump({"ultimo_arquivo": os.path.abspath(input_file), "atualizado_em": datetime.now().isoformat()}, f, ensure_ascii=False, indent=2)

    report = {
        "status": "ok",
        "arquivo_entrada": os.path.abspath(input_file),
        "arquivo_catalogo": os.path.abspath(output_path),
        "backup_gerado": backup_path,
        "total_linhas_origem": int(len(df.index)),
        "total_produtos_importados": len(produtos),
        "total_categorias": len(categorias),
        "total_erros": len(erros),
        "total_ignorados_sem_estoque": ignorados_sem_estoque,
        "mapeamento_colunas": mapping,
        "categorias": [c["id"] for c in categorias],
        "erros": erros[:100],
        "executado_em": datetime.now().isoformat(),
    }

    report_output = report_path or RELATORIO_PADRAO_PATH
    with open(report_output, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    return report


def parse_map_args(map_items: Optional[List[str]]) -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    if not map_items:
        return mapping

    for item in map_items:
        if "=" not in item:
            continue
        key, value = item.split("=", 1)
        key = key.strip()
        value = value.strip()
        if key and value:
            mapping[key] = value
    return mapping


def cli() -> None:
    parser = argparse.ArgumentParser(description="Importa catálogo do ASASYS para catalogo_produtos.json")
    parser.add_argument("input_file", help="Arquivo CSV/XLSX/XLS exportado do ASASYS")
    parser.add_argument("--output", default=CATALOGO_PADRAO_PATH, help="Caminho do catalogo_produtos.json")
    parser.add_argument("--config", default=CONFIG_PADRAO_PATH, help="Caminho do config_asasys.json")
    parser.add_argument("--report", default=RELATORIO_PADRAO_PATH, help="Caminho do relatório JSON")
    parser.add_argument(
        "--map",
        action="append",
        help="Mapeamento manual no formato campo=nome_coluna (pode repetir). Ex: --map nome=Descrição",
    )
    parser.add_argument(
        "--interactive-map",
        action="store_true",
        help="Pergunta mapeamento manual no terminal se colunas obrigatórias não forem detectadas",
    )

    args = parser.parse_args()
    manual_mapping = parse_map_args(args.map)

    report = import_asasys_file(
        input_file=args.input_file,
        output_catalog=args.output,
        config_path=args.config,
        manual_mapping=manual_mapping,
        report_path=args.report,
        interactive_mapping=args.interactive_map,
    )

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    cli()
