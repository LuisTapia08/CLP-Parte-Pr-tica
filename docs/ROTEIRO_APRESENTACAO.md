# Roteiro de estudo — "Onde está isso no código?"

Documento de estudo para a apresentação. Atualizado em 25/11/2026, **depois da volta do Modbus**: a tela agora fala com o CLP simulado por **Modbus TCP**.
Testes: `python -m unittest` → **Ran 16 tests … OK** (12 do Ladder + 4 do Modbus).

> Os números de linha valem para o código desta data. Se alguém editar os arquivos, eles mudam.
> Para os endereços, o caminho é sempre o mesmo: **`src/tags.py`** (mapa de tags) → **`src/clp/ladder.py`** (as 14 linhas) → **`CLP_Nivel_Agua/plc.xml`** (o original).

**Tudo da apresentação está nesta pasta `docs/`:**

| Arquivo | Para quê |
|---|---|
| `ROTEIRO_APRESENTACAO.md` (este) | Onde cada elemento da tela está no código, digital × analógico, 10 perguntas |
| `ROTEIRO_BANCA.md` / `guia_banca.html` | Roteiro da demonstração ao vivo, passo a passo |
| `MATRIZ_RASTREABILIDADE.md` | Tabela completa tag ↔ endereço ↔ Modbus ↔ linha do Ladder (gerada pelo código) |
| `CLP_entrega2_parte-pratica_v3.pptx` / `.pdf` | Slides atualizados para Modbus TCP |

---

## 0. O que mudou

**Mudou no código (hoje):**
- Antes desta atualização, a tela lia e escrevia **direto na memória** do CLP simulado, sem Modbus.
- Agora o CLP simulado abre um **servidor Modbus TCP em 127.0.0.1:502** (`src/clp/servidor_modbus.py`), e a tela é um **cliente Modbus** (`src/clp/cliente_modbus.py`, pymodbus 3.16.1). É o mesmo mapa de endereços e as mesmas funções da versão com Arduino. Só o transporte mudou: **TCP** (rede) em vez de **RTU** (serial USB).

**Arquivos antigos removidos:** os slides v1 e v2 (`slides/`), o `GUIA_DE_MONTAGEM.pdf`, o `CONFIGURACAO_SIMULACAO.pdf` e os restos compilados (`__pycache__`) da versão com Arduino/RTU foram apagados. A apresentação válida é a **v3 em `docs/`**.

---

## 1. Tabela: elemento da tela → tag → endereço → Modbus → código

### Como a tela está organizada (`src/interface/janela.py`)

```
┌── topo: título ....... "● CLP simulado (Ladder a cada 50 ms) · tela ↔ CLP por Modbus TCP 127.0.0.1:502" ──┐
│ ESQUERDA                │ CENTRO                                   │ DIREITA                              │
│ Reservatório (desenho)  │ Ladder ao vivo (14 linhas, clicáveis)    │ Painel de botões (%IX)  ← CAMPO       │
│ "55.3 %"                │                                          │ Comandos da IHM (%QX1.x) ← Modbus FC05│
│ NIVEL_RAW (%IW0) = ...  │ Eventos         │ Gráfico nível x tempo   │ Setpoints (%QW) + Enviar ← Modbus FC06│
│ Saídas (%QX0.x)         │                 │                         │ Processo simulado (falha) ← CAMPO     │
│ Memórias (%QX1.3–1.7)   │                 │                         │                                      │
└──────────────── rodapé: "Registro CSV ..." ─────────────────────────────────────────────────────────────┘
```

Captura atual: `imagens/supervisorio.png`.

### Quem fala com quem

```
 CAMPO (fios)                                CLP SIMULADO                                     CAMPO
 [botões da tela] ──forcar_entrada()──► entradas %IX ─┐                                  
                                                      ▼                                  
 [reservatório] ──leitura_a0()──► %IW0 ─────► ┌──────────────────────────────────┐ ──BOMBA %QX0.0──► [reservatório]
  processo.py                                  │ ClpSimulado._ciclo() a cada 50 ms │
                                               │  1. lê entradas  2. Ladder L1..L14 │
                                               │  3. atualiza saídas               │
                                               ├──────────────────────────────────┤
                                               │ ServidorModbus  TCP 127.0.0.1:502 │
                                               └──────────────────────────────────┘
                                                      ▲  FC05 / FC06        │ FC01 FC02 FC03 FC04
                                                      │  (comandos, SP)     ▼ (a cada 0,2 s)
                                               ┌──────────────────────────────────┐
                                               │ TELA = IHM = ClienteModbus        │
                                               └──────────────────────────────────┘
```

**Por que os botões não passam por Modbus?** Porque são o **campo**: representam os fios ligados nas entradas do CLP. No protocolo Modbus, entradas (discrete inputs `%IX` e input registers `%IW`) são **só leitura**, porque não existe função Modbus para escrever nelas. Num CLP real, também é assim: a IHM não aperta o botão físico.

### Legenda

- **Linha do Ladder**: L1 a L14. No Python, `src/clp/ladder.py:216–242`. No `plc.xml`, cada contato/bobina tem `localId` igual ao `id` do Python.
- **Modbus**: endereço e função usados de verdade entre a tela e o CLP simulado (mesmo mapa do OpenPLC). Bits: índice = `a*8 + b` (ex.: `%QX1.2` → 1·8+2 = **coil 10**).
  - FC01 ler coils · FC02 ler discrete inputs · FC03 ler holding · FC04 ler input register · **FC05** escrever 1 coil · **FC06** escrever 1 holding.

### 1.1 Entradas digitais: "Painel de botões (entradas %IX)" (o campo)

| Na tela | Tag | Endereço | Modbus (só leitura) | Linha do Ladder | Controle | Código que muda a entrada |
|---|---|---|---|---|---|---|
| Botão **segure** (BT_LIGA) | `BT_LIGA` | `%IX0.0` | discrete input 0 (FC02) | **L1** | `painel_controles.py:62–73` | `Supervisorio.entrada()` `janela.py:200` → `ClpSimulado.forcar_entrada()` `simulado.py:68` |
| Botão **segure (abre)** (NF) | `BT_DESLIGA` | `%IX0.1` | discrete input 1 | **L1** (série), **L8** (NF, rearme) | `painel_controles.py:70–73` | idem |
| Caixa **MANUAL** | `CH_MANUAL` | `%IX0.2` | discrete input 2 | **L6**, **L11** | `painel_controles.py:64–67` | idem |
| Botão **segure** (BT_BOMBA_MAN) | `BT_BOMBA_MAN` | `%IX0.3` | discrete input 3 | **L6** (ramo manual) | `painel_controles.py:62–73` | idem |

A tela **lê** essas entradas de volta pelo Modbus (FC02), em `ClienteModbus.ler()` `cliente_modbus.py:49`, para acender a lâmpada ao lado do botão.
Evento na tela: `CAMPO CH_MANUAL = 1 (%IX0.2, fio do painel) → lido em L6, L11`.

### 1.2 Comandos da IHM: "Comandos da IHM (pulso → %QX1.x)"

| Na tela | Tag | Endereço | Modbus | Linha do Ladder | Controle | Código |
|---|---|---|---|---|---|---|
| Botão **Ligar** | `CMD_LIGA_REM` | `%QX1.0` | **coil 8, FC05** | lido em **L1** · zerado em **L12** | `painel_controles.py:77–79` | `Supervisorio.comando()` `janela.py:208` → `ClienteModbus.escrever()` `cliente_modbus.py:56` (`write_coil`, linha 61) → servidor `MemoriaModbus.async_setValues()` `servidor_modbus.py:75` → `ClpSimulado.escrever()` `simulado.py:60` |
| Botão **Desligar** | `CMD_DESL_REM` | `%QX1.1` | **coil 9, FC05** | lido em **L1** (NF) · zerado em **L13** | idem | idem |
| Botão **Reconhecer** | `CMD_RECONHECE` | `%QX1.2` | **coil 10, FC05** | lido em **L8** · zerado em **L14** | idem | idem |

"Pulso": a tela só escreve 1. O próprio Ladder volta o bit para 0 nas linhas 12–14 (`ladder.py:240–242`).
Evento na tela: `IHM   CMD_LIGA_REM := 1 (%QX1.0, Modbus FC05 write_coil, coil 8) → lido em L1, L12 · escrito em L12 (RESET)`.

### 1.3 Setpoints: "Setpoints (% → valor bruto → %QW)"

| Na tela | Tag | Endereço | Modbus | Linha do Ladder | Controle | Código |
|---|---|---|---|---|---|---|
| Campo **SP_MIN** (padrão 25) | `SP_MIN` | `%QW3` | **holding 3, FC06** | **L2** (bloco LE) | `painel_controles.py:84–87` | `Supervisorio.enviar_setpoints()` `janela.py:219` → `raw_de_pct()` `extras/calibracao.py:16` → `ClienteModbus.escrever()` (`write_register`, `cliente_modbus.py:64`) |
| Campo **SP_MAX** (padrão 75) | `SP_MAX` | `%QW4` | **holding 4, FC06** | **L3** (bloco GE) | idem | idem |
| Botão **Enviar setpoints** | — | — | — | — | `painel_controles.py:90–91` | valida `0 ≤ min < max ≤ 100` e diferença ≥ 10 % (`janela.py:224–227`) |
| Texto "no CLP: SP_MIN=9600 (25%) · SP_MAX=28800 (75%)" | `SP_MIN/MAX` | `%QW3/4` | holding 3/4, **FC03** (leitura) | — | `painel_controles.py:92` | `janela.py:166`, valor lido de volta do CLP |

Conversão: 25 % de 600 contagens = 150 × 64 = **9600**; 75 % → **28800**, iguais aos valores iniciais do `plc.xml`.

### 1.4 Nível (lado esquerdo)

| Na tela | Tag | Endereço | Modbus | Ladder | Desenho | Origem do valor |
|---|---|---|---|---|---|---|
| **Reservatório** (água, linhas SP_MIN/SP_MAX, círculo da bomba) | `NIVEL_RAW`, `SP_*`, `BOMBA` | `%IW0`, `%QW3/4`, `%QX0.0` | IR 0, HR 3/4, coil 0 | L2, L3, L6 | `desenho.py:7` | `janela.py:171` |
| Número **"xx.x %"** | `NIVEL_RAW` | `%IW0` | **input register 0, FC04** | L2, L3 | `janela.py:76`, atualiza em `:162` | `pct()` `extras/calibracao.py:9` |
| **"NIVEL_RAW (%IW0) = …"** | `NIVEL_RAW` | `%IW0` | IR 0, FC04 | L2, L3 | `janela.py:78`, atualiza em `:163` | valor bruto lido por Modbus |
| **Gráfico nível × tempo** | `NIVEL_RAW`, `BOMBA` | — | — | — | `desenho.py:25` | histórico em `janela.py:159` |

Quem gera o nível: `Reservatorio.leitura_a0()` `src/clp/processo.py:23` (A/D 0..1023 × 64, ruído ±2), copiado para `%IW0` em `simulado.py:36`.

### 1.5 Saídas e memórias (lado esquerdo, só leitura, FC01)

| Lâmpada | Tag | Endereço | Modbus | Escrita no Ladder | Lida no Ladder | Pino (projeto físico) |
|---|---|---|---|---|---|---|
| BOMBA | `BOMBA` | `%QX0.0` | coil 0 | **L6** | L7 | D7 |
| LED_SISTEMA | `LED_SISTEMA` | `%QX0.1` | coil 1 | **L9** | — | D8 |
| LED_ALARME | `LED_ALARME` | `%QX0.2` | coil 2 | **L10** | — | D12 |
| LED_MANUAL | `LED_MANUAL` | `%QX0.3` | coil 3 | **L11** | — | D13 |
| SISTEMA_ON | `SISTEMA_ON` | `%QX1.3` | coil 11 | **L1** (selo) | L1, L6, L9 | — |
| DEMANDA | `DEMANDA` | `%QX1.4` | coil 12 | **L4** (SET), **L5** (RESET) | L6 | — |
| ALARME | `ALARME` | `%QX1.5` | coil 13 | **L7** (SET), **L8** (RESET) | L6, L10 | — |
| NIVEL_BAIXO | `NIVEL_BAIXO` | `%QX1.6` | coil 14 | **L2** | L4 | — |
| NIVEL_ALTO | `NIVEL_ALTO` | `%QX1.7` | coil 15 | **L3** | L5, L6 | — |

Todas chegam numa leitura só: `read_coils(0, count=16)` em `cliente_modbus.py:48`, chamada a cada 0,2 s por `Supervisorio._laco_leitura()` `janela.py:142–151`. As lâmpadas: `PainelSaidas` `painel_controles.py:116–132`.

### 1.6 Outros elementos

| Na tela | O que é | Código |
|---|---|---|
| **Status no topo** | Confirma CLP rodando e tela ligada por Modbus TCP. Fica vermelho com "Falha Modbus" se a comunicação cair. | `janela.py:137`, `:148` |
| **Ladder ao vivo** | As 14 linhas desenhadas a partir do estado lido por Modbus. Verde = contato fechado, azul = bobina energizada. Clique = explicação. | `painel_rastreio.py` |
| **Eventos** | `CAMPO …` (botões), `IHM … Modbus FC05/FC06 …` (escritas), `TAG 0→1 (escrito em Lx)` (o que o Ladder mudou) | `janela.py:174`, `:192` |
| Caixa **"Falha: bomba gira a seco"** | **Não é tag do CLP**: muda a física (a água não sobe) para o TON da L7 disparar o alarme | `janela.py:241` → `processo.py:20` |

**Limitação:** o tempo decorrido do TON (ET) não aparece no Ladder ao vivo, porque é variável interna do CLP e não tem endereço Modbus (igual no OpenPLC). O alarme continua funcionando; ele só não mostra a contagem.

---

## 2. Os endereços do Python batem com os do Ladder?

**Sim. Todas as 19 tags batem, e o Modbus usa os mesmos índices.**

| Fonte | Onde |
|---|---|
| Ladder original | `CLP_Nivel_Agua/plc.xml`, linha 16 (`address=`) |
| Ladder em ST | `CLP_Nivel_Agua/NivelAgua_equivalente_ST.txt:8–26` |
| Mapa Python | `src/tags.py:35–58` (`endereco`, `area`, `indice`) |
| Servidor Modbus | `servidor_modbus.py:29–34` (função → área, tamanho, tag por índice) |
| Cliente Modbus | `cliente_modbus.py:44–68` (usa `area`/`indice` de `tags.py`, sem número fixo no código) |

**Testes automáticos:**
- `test_ladder.py:58` (`test_enderecos_das_tags`): endereço de cada tag = `address` do `plc.xml`, e `indice = a*8 + b`.
- `test_ladder.py:36` (`test_contatos_e_bobinas`): cada contato/bobina = mesmo `localId` do `plc.xml`.
- `test_modbus.py:50` (`test_mapa_de_enderecos`): pela rede, holding 3 = 9600, holding 4 = 28800, entrada 1 (DESLIGA NF) = 1, chave MANUAL aparece na entrada 2 e acende o coil 3, nível em múltiplo de 64.
- `test_modbus.py:64`: FC05 no coil 8 liga o sistema (coil 11) e a L12 zera o pulso; FC05 no coil 9 desliga.
- `test_modbus.py:73`: FC06 nos holdings 3/4 muda os setpoints no CLP.
- `test_modbus.py:82`: escrita em entrada é recusada; coil 16 e holding 5 dão erro Modbus.

### Comparação com a sua tabela anotada

| Item | Sua anotação | Arquivos | Situação |
|---|---|---|---|
| Entradas, NIVEL_RAW, BOMBA, LEDs | %IX0.0–0.3, %IW0, %QX0.0–0.3 | igual | ✅ |
| Comandos | "CMD_DESL" | nome certo: **`CMD_DESL_REM`** | ⚠️ só o nome |
| Comandos | coils 8–10 | igual, escritos por FC05 | ✅ |
| SP_MIN / SP_MAX | %QW3/%QW4, HR 3/4 | igual, escritos por FC06 | ✅ |
| Faltou | — | memórias `%QX1.3–1.7` = coils 11–15 | ➕ |

As memórias internas estão em `%QX1.3–1.7` (e não em `%MX`) **para o supervisório conseguir lê-las por Modbus** (`src/tags.py:50`).

**Divergências no código: nenhuma.**

---

## 3. "Cadê o CLP?": como funciona de fato

### Resposta direta

O CLP é o **`ClpSimulado`** (`src/clp/simulado.py`). Ele roda numa thread própria, executa as 14 linhas do Ladder a cada **50 ms** e **responde Modbus TCP na porta 502**, como o OpenPLC Runtime responderia. A tela não toca na memória dele: ela é um **cliente Modbus**.

Quando você roda `python main.py`, `Supervisorio.iniciar_clp()` (`janela.py:114`) sobe três peças:
1. `ClpSimulado(...).conectar()`: começa a varredura de 50 ms (`simulado.py:40–51`), o mesmo período da tarefa do `plc.xml` (`interval="T#50ms"`).
2. `ServidorModbus(clp, "127.0.0.1", 502).iniciar()` (`janela.py:121`): abre o servidor. Cada pedido Modbus cai em `MemoriaModbus.async_getValues` / `async_setValues` (`servidor_modbus.py:58`, `:75`), que leem ou escrevem a tabela de variáveis do CLP.
3. `ClienteModbus("127.0.0.1", 502).conectar()` (`janela.py:123`): a tela conecta como IHM.

Depois disso:
- a cada 0,2 s, a tela faz **4 pedidos**: FC01 coils 0–15, FC02 entradas 0–7, FC04 input register 0, FC03 holdings 0–4 (`cliente_modbus.py:48–51`);
- botões Ligar/Desligar/Reconhecer → **FC05**; Enviar setpoints → **FC06**.

### O que é simulado e o que é real

| Peça | Real ou simulado |
|---|---|
| Lógica de controle | **A do `plc.xml`**: `ladder.py` é conferido elemento por elemento pelo teste |
| Ciclo de varredura | Simulado no Python, 50 ms, mesma ordem (entradas → L1..L14 → saídas) |
| Comunicação tela ↔ CLP | **Modbus TCP de verdade** (pymodbus, socket TCP em 127.0.0.1:502) |
| Botões, chave, sensor, reservatório | Simulados ("campo") |
| Hardware (Arduino, OpenPLC Runtime) | Não usado na demonstração |

**Não confirmei** que o `plc.xml` compila e roda no OpenPLC Runtime real: não há registro disso nesta pasta (o slide antigo dizia que sim).

### Frase para falar em voz alta

> "O CLP é o `simulado.py`. Ele faz o ciclo de varredura a cada 50 ms (lê as entradas, executa as 14 linhas do Ladder e atualiza as saídas) e responde Modbus TCP na porta 502, igual ao OpenPLC Runtime. A tela é só a IHM, um cliente Modbus: lê coils, entradas, o nível e os setpoints, e escreve só os comandos, com FC05 nos coils 8 a 10, e os setpoints, com FC06 nos holdings 3 e 4. Quem decide ligar a bomba é sempre o Ladder, e um teste confere que as 14 linhas são iguais ao `plc.xml`. Com hardware, era o mesmo mapa, só que em Modbus RTU pela USB."

---

## 4. Entrada digital × entrada analógica (explicação simples)

**Pense num interruptor de luz e num termômetro.**

### Digital = interruptor: só SIM ou NÃO

- O CLP pergunta: "o botão está apertado?". A resposta é **1** ou **0**. Não existe meio-termo.
- Neste projeto: **BT_LIGA, BT_DESLIGA, CH_MANUAL, BT_BOMBA_MAN**. Endereço com **X** (bit): `%IX0.0` = entrada (**I**), bit (**X**), byte 0, bit 0. Tipo `BOOL`.
- No Modbus: **discrete input** (1 bit, função FC02).
- **BT_DESLIGA é NF (normalmente fechado):** solto manda **1**, apertado manda **0**. Se o fio partir, o CLP "vê" 0, como se alguém tivesse apertado DESLIGA, e para. É segurança: a falha leva ao estado seguro.

### Analógica = termômetro: responde "quanto"

- O CLP pergunta: "quanta água tem?". A resposta é um **número**.
- Neste projeto: **NIVEL_RAW**, o sensor de nível. Endereço com **W** (word, 16 bits): `%IW0`. Tipo `UINT`.
- No Modbus: **input register** (16 bits, função FC04).
- Caminho do número: tensão do sensor (0 a 5 V) → conversor A/D: **0 a 1023** → OpenPLC multiplica por **64** → **0 a 65472** (`src/tags.py:67`).
- Reservatório cheio ≈ 600 contagens (`src/config.py:15`) → 600 × 64 = 38400.

### Como o Ladder usa cada um

| | Digital | Analógica |
|---|---|---|
| Exemplo | BT_LIGA | NIVEL_RAW |
| Valor | 0 ou 1 | 0 a 65472 |
| Modbus | discrete input (FC02) | input register (FC04) |
| No Ladder | **contato** `┤ ├` / `┤/├` (L1, L6, L8, L11) | **comparador** LE (≤) e GE (≥) (L2, L3) |
| Vira digital? | já é | sim: L2 gera o bit **NIVEL_BAIXO**, L3 gera **NIVEL_ALTO** |

**Ideia-chave:** o Ladder não usa o número do nível direto para ligar a bomba. Primeiro **compara** com os setpoints (L2, L3) e gera dois bits SIM/NÃO. Daí em diante, tudo é digital (L4 a L6).

As **saídas** são todas digitais (`%QX`, coils). Os setpoints `%QW3/4` são números (holding registers), mas não vão para pino nenhum: são memória usada nas comparações.

---

## 5. As 10 perguntas mais prováveis (respostas curtas)

**1. "Cadê o CLP?"**
> É o `simulado.py`: varre as 14 linhas do Ladder a cada 50 ms e responde Modbus TCP na porta 502, como o OpenPLC. A tela é um cliente Modbus. Um teste confere que as 14 linhas são iguais ao `plc.xml`.

**2. "Onde o botão Ligar aparece no Ladder e no código?"**
> Ele manda FC05 no coil 8, que é o `CMD_LIGA_REM`, `%QX1.0`. No Ladder, é um contato em paralelo com BT_LIGA na linha 1, que liga SISTEMA_ON, e a linha 12 zera o bit. No Python: `comando()` em `janela.py` chama `escrever()` do `cliente_modbus.py`.

**3. "Quais funções Modbus vocês usam?"**
> Para ler: FC01 nos coils, FC02 nas entradas, FC03 nos holdings dos setpoints e FC04 no input register do nível. Para escrever: FC05 num coil, para os comandos, e FC06 num holding, para os setpoints. A tela faz as 4 leituras a cada 0,2 s.

**4. "Por que os botões do painel não vão por Modbus?"**
> Porque são o campo, os fios ligados nas entradas. No Modbus, entrada é só leitura: não existe função para escrever um discrete input ou um input register. Por isso a IHM tem os comandos remotos em coils separados (8 a 10). Isso foi testado: escrita em entrada é recusada.

**5. "Por que TCP e não RTU, como no slide antigo?"**
> RTU é serial, era o cabo USB com o Arduino. Sem o Arduino, o CLP está no próprio PC, e o jeito natural é Modbus TCP. As funções e os endereços são os mesmos; só muda o transporte. O OpenPLC Runtime também usa TCP na porta 502.

**6. "Por que o comando remoto é um pulso?"**
> Se ficasse em 1, o selo da linha 1 nunca abriria e o Desligar seria ignorado. A tela só escreve 1 e o Ladder zera nas linhas 12 a 14. Se a IHM travar, o bit não fica preso.

**7. "Por que o DESLIGA é NF?"**
> Segurança: solto vale 1; se o fio romper, vale 0 e o sistema desliga. Na linha 1, ele está em série, então tem prioridade sobre o LIGA. Também rearma o alarme na linha 8.

**8. "O que é histerese e onde está?"**
> Liga no mínimo e só desliga no máximo. Linha 4: SET em DEMANDA no nível baixo. Linha 5: RESET no nível alto. Entre os dois, DEMANDA guarda o estado. Sem isso, a bomba ficaria ligando e desligando em volta de um ponto só.

**9. "Como funciona o alarme de bomba a seco?"**
> Linha 7: um TON de 60 s conta enquanto BOMBA = 1. Se completar, arma ALARME (SET), e o NF de ALARME na linha 6 corta a bomba. Rearme na linha 8, pelo DESLIGA ou pelo Reconhecer (FC05 no coil 10). Na tela, eu simulo com "Falha: bomba gira a seco", que não é tag do CLP.

**10. "O Python pode ligar a bomba direto?"**
> A tela não faz isso: ela só escreve os coils 8 a 10 e os holdings 3 e 4. A BOMBA é o coil 0, escrito pela linha 6. Mesmo que alguém mandasse FC05 no coil 0, a linha 6 sobrescreveria no ciclo seguinte (50 ms), igual num OpenPLC real.

**Bônus:**
- *"Como saber que está passando por Modbus mesmo?"* → O status no topo mostra "Modbus TCP 127.0.0.1:502"; cada escrita aparece nos eventos com a função (FC05/FC06); e `tests/test_modbus.py` testa tudo pela rede, numa porta livre.
- *"Funcionaria com o OpenPLC real?"* → O cliente usa o mesmo mapa, então bastaria apontar `MODBUS_HOST`/`MODBUS_PORTA` (`src/config.py`) para ele. Mas aí os botões e o sensor viriam do hardware, e não da tela. **Não testei** com o OpenPLC Runtime.
- *"%IX, %QX, %IW, %QW?"* → I = entrada, Q = saída; X = bit, W = palavra de 16 bits. No Modbus: discrete input, coil, input register, holding register.
