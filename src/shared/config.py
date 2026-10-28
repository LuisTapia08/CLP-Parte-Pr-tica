"""Leitura e gravacao do config.json (porta, slave ID e calibracao do sensor)."""
import json

from src.shared.constants import ARQ_CFG, CFG_PADRAO


def carregar_cfg():
    try:
        with open(ARQ_CFG, encoding="utf-8") as f:
            return {**CFG_PADRAO, **json.load(f)}
    except Exception:
        return dict(CFG_PADRAO)


def salvar_cfg(cfg):
    with open(ARQ_CFG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
