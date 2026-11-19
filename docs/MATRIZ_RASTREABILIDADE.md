# Matriz de rastreabilidade — Interface ↔ Ladder

> **Arquivo gerado** por `python -m src.gerar_matriz` a partir de `src/tags.py` e `src/clp/ladder.py`.
> A tabela do Ladder em Python e conferida contra o `plc.xml` pelo teste `tests/test_ladder.py`.
> Nao edite a mao: altere o codigo e gere de novo.

Legenda: **L** = linha (rung) do Ladder · NA `┤ ├` · NF `┤/ ├` · `( )` bobina · `(S)` SET · `(R)` RESET

## 1. Controles da tela → tag → Ladder

| Controle na tela | Tag (Ladder) | Endereco IEC | Lido em | Escrito por | O que acontece |
|---|---|---|---|---|---|
| Botao **segure** de BT_LIGA | `BT_LIGA` | `%IX0.0` | L1 | botao do painel | Enquanto segura: contato NA fecha na L1 → SISTEMA_ON = 1 e se SELA (contato SISTEMA_ON em paralelo). Ao soltar, continua ligado. L9 acende LED_SISTEMA. |
| Botao **segure (abre)** de BT_DESLIGA | `BT_DESLIGA` | `%IX0.1` | L1, L8 | botao do painel | Botao NF: em repouso vale 1. Enquanto segura vale 0 → abre o contato em serie da L1 (quebra o selo: SISTEMA_ON = 0) e fecha o contato NF da L8 (RESET do ALARME). |
| Caixa **MANUAL** de CH_MANUAL | `CH_MANUAL` | `%IX0.2` | L6, L11 | botao do painel | Marcada: na L6 o ramo AUTO (┤/CH_MANUAL├ ┤DEMANDA├) abre e o ramo MANUAL (┤CH_MANUAL├ ┤BT_BOMBA_MAN├ ┤/NIVEL_ALTO├) passa a valer. L11 acende LED_MANUAL. |
| Botao **segure** de BT_BOMBA_MAN | `BT_BOMBA_MAN` | `%IX0.3` | L6 | botao do painel | So age com CH_MANUAL = 1 e SISTEMA_ON = 1 e ALARME = 0: BOMBA = 1 enquanto segura (L6). Intertravamento: com NIVEL_ALTO = 1 o contato NF abre e a bomba nao liga. |
| Botao **Ligar** | `CMD_LIGA_REM` | `%QX1.0` | L1, L12 | L12 (RESET) + tela (pulso) | Pulso da tela. Mesmo efeito do BT_LIGA na L1 (ramo em paralelo). A L12 zera o bit no mesmo ciclo. |
| Botao **Desligar** | `CMD_DESL_REM` | `%QX1.1` | L1, L13 | L13 (RESET) + tela (pulso) | Pulso da tela. Contato NF em serie na L1 abre → SISTEMA_ON = 0. A L13 zera o bit. |
| Botao **Reconhecer** | `CMD_RECONHECE` | `%QX1.2` | L8, L14 | L14 (RESET) + tela (pulso) | Pulso da tela. Fecha o ramo da L8 → RESET do ALARME. A L14 zera o bit. |
| Campo **SP_MIN** + Enviar | `SP_MIN` | `%QW3` | L2 | tela | Tela converte % → valor bruto e escreve %QW3. L2 passa a comparar NIVEL_RAW <= novo SP_MIN. |
| Campo **SP_MAX** + Enviar | `SP_MAX` | `%QW4` | L3 | tela | Escreve %QW4. L3 passa a comparar NIVEL_RAW >= novo SP_MAX. |
| Caixa **Falha: bomba gira a seco** | — (processo, fora do CLP) | — | — | — | Agua para de entrar. Com BOMBA = 1 por 60 s o TON_SECO da L7 da SET em ALARME; no ciclo seguinte o NF ┤/ALARME├ da L6 abre e a bomba desliga. |

## 2. Todas as tags

| Tag | Endereco | Papel | Descricao | Lida em | Escrita por |
|---|---|---|---|---|---|
| `BT_LIGA` | `%IX0.0` | entrada | Botao LIGA (NA, pulsador) | L1 | botao do painel |
| `BT_DESLIGA` | `%IX0.1` | entrada | Botao DESLIGA (NF: 1 = solto, 0 = apertado) | L1, L8 | botao do painel |
| `CH_MANUAL` | `%IX0.2` | entrada | Chave AUTO(0) / MANUAL(1) | L6, L11 | botao do painel |
| `BT_BOMBA_MAN` | `%IX0.3` | entrada | Botao da bomba no modo manual (NA) | L6 | botao do painel |
| `NIVEL_RAW` | `%IW0` | analogica | Nivel do reservatorio (analogRead x 64) | L2, L3 | sensor (processo simulado) |
| `BOMBA` | `%QX0.0` | saida | Bomba (LED indicador no prototipo) | L7 | L6 (bobina) |
| `LED_SISTEMA` | `%QX0.1` | saida | LED sistema ligado | — | L9 (bobina) |
| `LED_ALARME` | `%QX0.2` | saida | LED de alarme | — | L10 (bobina) |
| `LED_MANUAL` | `%QX0.3` | saida | LED modo manual | — | L11 (bobina) |
| `CMD_LIGA_REM` | `%QX1.0` | comando | Comando remoto LIGA (pulso do Python) | L1, L12 | L12 (RESET) + tela (pulso) |
| `CMD_DESL_REM` | `%QX1.1` | comando | Comando remoto DESLIGA (pulso do Python) | L1, L13 | L13 (RESET) + tela (pulso) |
| `CMD_RECONHECE` | `%QX1.2` | comando | Comando remoto RECONHECER alarme (pulso) | L8, L14 | L14 (RESET) + tela (pulso) |
| `SISTEMA_ON` | `%QX1.3` | memoria | Sistema ligado (selo da linha 1) | L1, L6, L9 | L1 (bobina) |
| `DEMANDA` | `%QX1.4` | memoria | Pedido de enchimento (histerese S/R) | L6 | L4 (SET), L5 (RESET) |
| `ALARME` | `%QX1.5` | memoria | Alarme de bomba a seco (TON 60 s) | L6, L10 | L7 (SET), L8 (RESET) |
| `NIVEL_BAIXO` | `%QX1.6` | memoria | NIVEL_RAW <= SP_MIN | L4 | L2 (bobina) |
| `NIVEL_ALTO` | `%QX1.7` | memoria | NIVEL_RAW >= SP_MAX | L5, L6 | L3 (bobina) |
| `SP_MIN` | `%QW3` | setpoint | Liga a bomba abaixo deste valor (inicial 9600) | L2 | tela |
| `SP_MAX` | `%QW4` | setpoint | Desliga a bomba acima deste valor (inicial 28800) | L3 | tela |

## 3. As 14 linhas do Ladder

| Linha | O que faz | Logica (esquerda → direita) | Bobina | plc.xml (localId) |
|---|---|---|---|---|
| L1 | Liga/desliga com selo | `[ ┤BT_LIGA├ OU ┤CMD_LIGA_REM├ OU ┤SISTEMA_ON├ ]─┤BT_DESLIGA├─┤/CMD_DESL_REM├` | `( SISTEMA_ON )` | comentario 1, bobina 8 |
| L2 | Nível chegou no mínimo? | `[LE: NIVEL_RAW <= SP_MIN]` | `( NIVEL_BAIXO )` | comentario 10, bobina 15 |
| L3 | Nível chegou no máximo? | `[GE: NIVEL_RAW >= SP_MAX]` | `( NIVEL_ALTO )` | comentario 17, bobina 22 |
| L4 | No mínimo: pede água (SET) | `┤NIVEL_BAIXO├` | `(S DEMANDA )` | comentario 24, bobina 27 |
| L5 | No máximo: para de pedir (RESET) | `┤NIVEL_ALTO├` | `(R DEMANDA )` | comentario 24, bobina 29 |
| L6 | Liga a bomba (AUTO ou MANUAL) | `┤SISTEMA_ON├─┤/ALARME├─[ ┤/CH_MANUAL├─┤DEMANDA├ OU ┤CH_MANUAL├─┤BT_BOMBA_MAN├─┤/NIVEL_ALTO├ ]` | `( BOMBA )` | comentario 31, bobina 40 |
| L7 | 60 s de bomba sem encher: alarme | `┤BOMBA├─[TON_SECO PT=60s]` | `(S ALARME )` | comentario 42, bobina 47 |
| L8 | Rearme do alarme | `[ ┤/BT_DESLIGA├ OU ┤CMD_RECONHECE├ ]` | `(R ALARME )` | comentario 49, bobina 53 |
| L9 | LED sistema | `┤SISTEMA_ON├` | `( LED_SISTEMA )` | comentario 55, bobina 58 |
| L10 | LED alarme | `┤ALARME├` | `( LED_ALARME )` | comentario 55, bobina 60 |
| L11 | LED manual | `┤CH_MANUAL├` | `( LED_MANUAL )` | comentario 55, bobina 62 |
| L12 | Zera o comando Ligar | `┤CMD_LIGA_REM├` | `(R CMD_LIGA_REM )` | comentario 64, bobina 67 |
| L13 | Zera o comando Desligar | `┤CMD_DESL_REM├` | `(R CMD_DESL_REM )` | comentario 64, bobina 69 |
| L14 | Zera o comando Reconhecer | `┤CMD_RECONHECE├` | `(R CMD_RECONHECE )` | comentario 64, bobina 71 |

## 4. Cruzamento tag × linha

`L` = a linha le a tag (contato/comparador) · `B` = bobina comum · `S` = SET · `R` = RESET

| Tag | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | L9 | L10 | L11 | L12 | L13 | L14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `BT_LIGA` | L |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `BT_DESLIGA` | L |  |  |  |  |  |  | L |  |  |  |  |  |  |
| `CH_MANUAL` |  |  |  |  |  | L |  |  |  |  | L |  |  |  |
| `BT_BOMBA_MAN` |  |  |  |  |  | L |  |  |  |  |  |  |  |  |
| `NIVEL_RAW` |  | L | L |  |  |  |  |  |  |  |  |  |  |  |
| `BOMBA` |  |  |  |  |  | B | L |  |  |  |  |  |  |  |
| `LED_SISTEMA` |  |  |  |  |  |  |  |  | B |  |  |  |  |  |
| `LED_ALARME` |  |  |  |  |  |  |  |  |  | B |  |  |  |  |
| `LED_MANUAL` |  |  |  |  |  |  |  |  |  |  | B |  |  |  |
| `CMD_LIGA_REM` | L |  |  |  |  |  |  |  |  |  |  | LR |  |  |
| `CMD_DESL_REM` | L |  |  |  |  |  |  |  |  |  |  |  | LR |  |
| `CMD_RECONHECE` |  |  |  |  |  |  |  | L |  |  |  |  |  | LR |
| `SISTEMA_ON` | LB |  |  |  |  | L |  |  | L |  |  |  |  |  |
| `DEMANDA` |  |  |  | S | R | L |  |  |  |  |  |  |  |  |
| `ALARME` |  |  |  |  |  | L | S | R |  | L |  |  |  |  |
| `NIVEL_BAIXO` |  | B |  | L |  |  |  |  |  |  |  |  |  |  |
| `NIVEL_ALTO` |  |  | B |  | L | L |  |  |  |  |  |  |  |  |
| `SP_MIN` |  | L |  |  |  |  |  |  |  |  |  |  |  |  |
| `SP_MAX` |  |  | L |  |  |  |  |  |  |  |  |  |  |  |
