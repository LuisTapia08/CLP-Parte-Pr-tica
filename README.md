# CLP — Controle de Nível de Água (simulador)

Parte prática da disciplina de **Controladores Lógicos Programáveis** — Engenharia de Computação, Faculdade Martha Falcão.

O programa de controle foi feito em **Ladder** no OpenPLC Editor (`CLP_Nivel_Agua/plc.xml`, 14 linhas). Um **simulador em Python** executa essas mesmas 14 linhas a cada 50 ms, como um CLP faria, e uma tela em Tkinter faz o papel do painel de botões e da IHM. Não há hardware: o reservatório e o sensor também são simulados.

> A tela **não** aciona a bomba diretamente. Quem decide ligar ou desligar é sempre o Ladder.

```
[ painel de botões ] ──%IX──► [ CLP simulado: Ladder, 14 linhas ] ──%QX0.0──► BOMBA ──► reservatório
                                      ▲            │                                      │
        comandos %QX1.x, setpoints %QW│            │ leitura de todas as tags  NIVEL_RAW %IW0
                                      │            ▼                                      │
                              [ tela / IHM ] ◄────────────────────────────────────────────┘
```

## Executando

Só precisa de Python 3 com Tkinter (já vem no instalador do Windows).

```powershell
python main.py               # abre a tela com o CLP simulado
python main.py --registrar   # idem, gravando o ensaio em registros/*.csv
python -m unittest -v        # 12 testes
python -m src.gerar_matriz   # regenera docs/MATRIZ_RASTREABILIDADE.md
```

## A tela

- **Ladder ao vivo**: as 14 linhas, com contatos fechados em verde e bobinas energizadas em azul. Clicar numa linha explica por que ela está ou não energizada.
- **Passar o mouse** sobre qualquer controle destaca a tag em todas as linhas onde ela aparece.
- **Painel de botões** (entradas `%IX`): BT_LIGA, BT_DESLIGA (NF), CH_MANUAL, BT_BOMBA_MAN.
- **Comandos da IHM** (`%QX1.0–1.2`) e **setpoints** (`%QW3/%QW4`).
- **Falha "bomba a seco"**: mexe só no processo simulado, para demonstrar o alarme.
- **Eventos**: cada tag que mudou e qual linha do Ladder a escreveu.

## Estrutura

```
main.py                     ponto de entrada
CLP_Nivel_Agua/plc.xml      O LADDER (fonte da verdade, feito no OpenPLC Editor)
src/
  tags.py                   tabela única: nome da tag no Ladder → endereço IEC → descrição
  config.py                 períodos e escala do sensor simulado
  gerar_matriz.py           gera docs/MATRIZ_RASTREABILIDADE.md a partir do código
  clp/
    ladder.py               as 14 linhas como tabela (mesmos localId do plc.xml) + varredura
    simulado.py             CLP simulado: ciclo de 50 ms (entradas → Ladder → saídas)
    processo.py             reservatório e sensor simulados (fora do CLP)
    estado.py               fotografia {TAG: valor} lida pela tela
  interface/
    janela.py               montagem da tela, leitura periódica e log de eventos
    painel_rastreio.py      Ladder ao vivo + explicação por linha
    painel_controles.py     botões, comandos, setpoints e lâmpadas
    desenho.py, estilo.py   reservatório, gráfico, cores
  extras/                   conversão % ↔ valor bruto e registro CSV (opcional)
tests/test_ladder.py        igualdade com o plc.xml e cenários do Ladder
docs/
  MATRIZ_RASTREABILIDADE.md controle da tela ↔ tag ↔ endereço ↔ linha do Ladder
  ROTEIRO_BANCA.md          roteiro da apresentação + perguntas difíceis
  guia_banca.html           o mesmo guia, em página interativa
```

## Tags

| Tags | Endereço | Quem escreve |
|---|---|---|
| BT_LIGA, BT_DESLIGA, CH_MANUAL, BT_BOMBA_MAN | `%IX0.0`–`%IX0.3` | botões do painel |
| NIVEL_RAW | `%IW0` | sensor (processo simulado) |
| BOMBA, LED_SISTEMA, LED_ALARME, LED_MANUAL | `%QX0.0`–`%QX0.3` | Ladder (L6, L9–L11) |
| CMD_LIGA_REM, CMD_DESL_REM, CMD_RECONHECE | `%QX1.0`–`%QX1.2` | tela (pulso), zerados por L12–L14 |
| SISTEMA_ON, DEMANDA, ALARME, NIVEL_BAIXO, NIVEL_ALTO | `%QX1.3`–`%QX1.7` | Ladder (L1–L8) |
| SP_MIN, SP_MAX | `%QW3`, `%QW4` | tela |

A tabela completa está em [docs/MATRIZ_RASTREABILIDADE.md](docs/MATRIZ_RASTREABILIDADE.md).
