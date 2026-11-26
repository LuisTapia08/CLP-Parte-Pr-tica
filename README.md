# CLP — Controle de Nível de Água (simulador)

Parte prática da disciplina de **Controladores Lógicos Programáveis** — Engenharia de Computação, Faculdade Martha Falcão.

O programa de controle foi feito em **Ladder** no OpenPLC Editor (`CLP_Nivel_Agua/plc.xml`, 14 linhas). Um **CLP simulado em Python** executa essas mesmas 14 linhas a cada 50 ms, como um CLP faria, e responde **Modbus TCP** (127.0.0.1:502), como o OpenPLC Runtime. A tela em Tkinter é a **IHM**: um cliente Modbus que lê o estado do CLP e envia comandos e setpoints. Não há hardware: o reservatório, o sensor e os botões do painel (o "campo") também são simulados.

> A tela **não** aciona a bomba diretamente. Quem decide ligar ou desligar é sempre o Ladder.

```
  CAMPO (fios)                          CLP                                       CAMPO
[ painel de botões ] ──%IX──► [ CLP simulado: Ladder, 14 linhas ] ──%QX0.0──► BOMBA ──► reservatório
                              [ servidor Modbus TCP :502         ]                         │
                                      ▲            │                         NIVEL_RAW %IW0
     FC05 comandos %QX1.x,            │            │ FC01/FC02/FC03/FC04      ◄─────────────┘
     FC06 setpoints %QW               │            ▼ leitura de todas as tags
                              [ tela / IHM = cliente Modbus TCP ]
```

Os botões do painel agem direto nas entradas `%IX` (são os fios do campo): no Modbus, entradas são **só leitura**, então uma IHM não consegue escrevê-las, igual a um CLP real.

## Executando

Precisa de Python 3 com Tkinter (já vem no instalador do Windows) e da biblioteca `pymodbus`.

```powershell
pip install -r requirements.txt   # pymodbus 3.16.1
python main.py                    # abre a tela com o CLP simulado + Modbus TCP
python main.py --registrar        # idem, gravando o ensaio em registros/*.csv
python -m unittest -v             # 16 testes (Ladder + Modbus)
python -m src.gerar_matriz        # regenera docs/MATRIZ_RASTREABILIDADE.md
```

Se a porta 502 estiver ocupada, troque `MODBUS_PORTA` em `src/config.py`.

## Mapa Modbus (o mesmo do OpenPLC)

| Área Modbus | Funções | Endereço IEC | Tags |
|---|---|---|---|
| Coils 0–3 | FC01 | `%QX0.0–0.3` | BOMBA, LED_SISTEMA, LED_ALARME, LED_MANUAL |
| Coils 8–10 | FC01, **FC05** (pulso) | `%QX1.0–1.2` | CMD_LIGA_REM, CMD_DESL_REM, CMD_RECONHECE |
| Coils 11–15 | FC01 | `%QX1.3–1.7` | SISTEMA_ON, DEMANDA, ALARME, NIVEL_BAIXO, NIVEL_ALTO |
| Discrete inputs 0–3 | FC02 (só leitura) | `%IX0.0–0.3` | BT_LIGA, BT_DESLIGA, CH_MANUAL, BT_BOMBA_MAN |
| Input register 0 | FC04 (só leitura) | `%IW0` | NIVEL_RAW |
| Holding registers 3–4 | FC03, **FC06** | `%QW3`, `%QW4` | SP_MIN, SP_MAX |

## A tela

- **Ladder ao vivo**: as 14 linhas, com contatos fechados em verde e bobinas energizadas em azul. Clicar numa linha explica por que ela está ou não energizada.
- **Passar o mouse** sobre qualquer controle destaca a tag em todas as linhas onde ela aparece.
- **Painel de botões** (entradas `%IX`): BT_LIGA, BT_DESLIGA (NF), CH_MANUAL, BT_BOMBA_MAN.
- **Comandos da IHM** (`%QX1.0–1.2`) e **setpoints** (`%QW3/%QW4`).
- **Falha "bomba a seco"**: mexe só no processo simulado, para demonstrar o alarme.
- **Eventos**: cada tag que mudou e qual linha do Ladder a escreveu; cada escrita da IHM com a função Modbus usada (ex.: `FC05 write_coil, coil 8`).
- **Status no topo**: confirma que a tela está ligada ao CLP por Modbus TCP.

## Estrutura

```
main.py                     ponto de entrada
CLP_Nivel_Agua/plc.xml      O LADDER (fonte da verdade, feito no OpenPLC Editor)
src/
  tags.py                   tabela única: nome da tag no Ladder → endereço IEC → descrição
  config.py                 períodos, escala do sensor simulado e endereço Modbus
  gerar_matriz.py           gera docs/MATRIZ_RASTREABILIDADE.md a partir do código
  clp/
    ladder.py               as 14 linhas como tabela (mesmos localId do plc.xml) + varredura
    simulado.py             CLP simulado: ciclo de 50 ms (entradas → Ladder → saídas)
    servidor_modbus.py      servidor Modbus TCP do CLP (mesmo mapa do OpenPLC)
    cliente_modbus.py       cliente Modbus TCP usado pela tela (IHM)
    processo.py             reservatório e sensor simulados (fora do CLP)
    estado.py               fotografia {TAG: valor} lida pela tela
  interface/
    janela.py               montagem da tela, leitura periódica e log de eventos
    painel_rastreio.py      Ladder ao vivo + explicação por linha
    painel_controles.py     botões, comandos, setpoints e lâmpadas
    desenho.py, estilo.py   reservatório, gráfico, cores
  extras/                   conversão % ↔ valor bruto e registro CSV (opcional)
tests/test_ladder.py        igualdade com o plc.xml e cenários do Ladder
tests/test_modbus.py        mapa Modbus e comandos/setpoints pela rede
docs/                       TUDO da apresentação fica aqui
  ROTEIRO_APRESENTACAO.md   onde cada elemento da tela está no código + 10 perguntas
  ROTEIRO_BANCA.md          roteiro da demonstração ao vivo + perguntas difíceis
  guia_banca.html           o mesmo guia, em página interativa
  MATRIZ_RASTREABILIDADE.md controle da tela ↔ tag ↔ endereço ↔ Modbus ↔ linha do Ladder
  CLP_entrega2_parte-pratica_v3.pptx / .pdf   slides atualizados (Modbus TCP)
```

## Tags

| Tags | Endereço | Quem escreve |
|---|---|---|
| BT_LIGA, BT_DESLIGA, CH_MANUAL, BT_BOMBA_MAN | `%IX0.0`–`%IX0.3` | botões do painel |
| NIVEL_RAW | `%IW0` | sensor (processo simulado) |
| BOMBA, LED_SISTEMA, LED_ALARME, LED_MANUAL | `%QX0.0`–`%QX0.3` | Ladder (L6, L9–L11) |
| CMD_LIGA_REM, CMD_DESL_REM, CMD_RECONHECE | `%QX1.0`–`%QX1.2` | tela (pulso Modbus FC05), zerados por L12–L14 |
| SISTEMA_ON, DEMANDA, ALARME, NIVEL_BAIXO, NIVEL_ALTO | `%QX1.3`–`%QX1.7` | Ladder (L1–L8) |
| SP_MIN, SP_MAX | `%QW3`, `%QW4` | tela (Modbus FC06) |

A tabela completa está em [docs/MATRIZ_RASTREABILIDADE.md](docs/MATRIZ_RASTREABILIDADE.md).
