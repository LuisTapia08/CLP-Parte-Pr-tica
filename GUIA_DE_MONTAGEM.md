# Guia de montagem e programação — Protótipo CLP de Controle de Nível de Água

**Faculdade Martha Falcão — Engenharia de Computação — Prof. Guido Soprano**
Equipe: Caio Alecrim, Luís Tápia, Nickolas Castanheiras

---

## 0. Resumo rápido (leia primeiro)

* O **Arduino Uno é o CLP**: recebe o firmware do **OpenPLC** e executa o programa em **Ladder (IEC 61131‑3)**.
* O **Python é o supervisório** (IHM/SCADA): lê o CLP por **Modbus RTU** no cabo USB, mostra o processo, grava CSV e envia comandos.
* **Nesta versão não há bomba física.** A saída da bomba (`%QX0.0`, pino **D7**) acende um **LED azul**: LED aceso = “bomba ligada”. Quem faz o papel da bomba é a equipe, **colocando água no copo à mão** quando o LED acende (e tirando água para simular o consumo).
* Ordem de trabalho: **(1)** testar o supervisório em modo simulação → **(2)** instalar o OpenPLC e gravar o Arduino → **(3)** montar o circuito → **(4)** conectar o supervisório ao Arduino → **(5)** calibrar e testar.

### Por que sem bomba?
A bomba disponível (HAIZHI HZ‑300) é de **110–240 V AC** (ligada na tomada). Ter rede elétrica junto da água e de estudantes é um risco de choque. Por segurança, o atuador foi representado por uma **sinalização luminosa na saída do CLP**. Trocar o LED por uma **bomba DC 3–6 V acionada por ponte H L298N** (já disponível) **não exige nenhuma alteração no programa Ladder** — só na fiação (ver seção 12).

```
 ENTRADAS                    CLP (Arduino Uno)                 SAÍDAS
 sensor de nível A0  ──►  ┌──────────────────────────┐  ──►  D7  LED azul = BOMBA
 botões D2–D5 (opc.) ──►  │ Programa LADDER (OpenPLC) │  ──►  D8, D12, D13 LEDs (opc.)
                          │ ciclo de varredura 50 ms  │
                          └────────────┬─────────────┘
                                       │ Modbus RTU (USB, 115200 bps, ID 1)
                          ┌────────────┴─────────────┐
                          │ Supervisório em PYTHON   │  tela, gráfico, comandos,
                          │ (pymodbus + Tkinter)      │  setpoints e registro CSV
                          └──────────────────────────┘
```

| Camada | Ferramenta | O que faz | O que **não** faz |
|---|---|---|---|
| Controle (CLP) | OpenPLC Editor → Arduino Uno | Lê entradas, compara com setpoints, histerese, intertravamento, alarme, aciona a saída da bomba | — |
| Supervisão | Python 3 (`supervisorio.py`) | Exibe nível/estados, gráfico, envia LIGA/DESLIGA/RECONHECER e setpoints, grava CSV | Não aciona a saída da bomba diretamente |

> Prova na apresentação: com o Arduino alimentado (bateria 9 V ou power bank) e o **USB do PC desconectado**, o LED da bomba continua obedecendo ao nível — a lógica está no CLP.

---

## 1. Materiais

**Mínimo (funciona e cumpre o trabalho):**

| Qtd | Item | Uso |
|---|---|---|
| 1 | Arduino Uno + cabo USB | CLP |
| 1 | Sensor de nível de água analógico (“Water Sensor”, pinos `− + S`) | Entrada analógica A0 |
| 1 | LED (azul de preferência) + resistor 220 Ω | Saída D7 = BOMBA |
| 1 | Jumper/fio | 5V → D3 (simula o botão DESLIGA NF fechado) |
| 1 | Copo/garrafa PET estreita e alta + água + seringa ou colher | “Reservatório” |
| — | Protoboard e jumpers | Montagem |

**Completo (opcional, se houver peças):** 3 botões de pulso (LIGA, DESLIGA, BOMBA MANUAL), 1 chave alavanca (AUTO/MANUAL), 4 resistores 10 kΩ, 3 LEDs (verde, vermelho, amarelo) + 3 resistores 220 Ω.

**Sem os botões**, use os botões **Ligar / Desligar / Reconhecer alarme** do supervisório — eles mandam os mesmos comandos para o Ladder via Modbus.

> O sensor mede só ~4 cm de altura. Use um recipiente **estreito e alto** e fixe o sensor **na vertical**, com a ponta perto do fundo.

---

## 2. Mapa de entradas e saídas (tabela de endereçamento)

Mapa fixo do OpenPLC para o Arduino Uno.

| Tag (Ladder) | Endereço | Pino | Tipo | Função |
|---|---|---|---|---|
| `BT_LIGA` | `%IX0.0` | D2 | Entrada digital | Botão LIGA (NA) — opcional |
| `BT_DESLIGA` | `%IX0.1` | D3 | Entrada digital | DESLIGA NF: **precisa estar em 1** (botão NF ou fio 5V→D3) |
| `CH_MANUAL` | `%IX0.2` | D4 | Entrada digital | Chave AUTO (0) / MANUAL (1) — opcional |
| `BT_BOMBA_MAN` | `%IX0.3` | D5 | Entrada digital | Botão da bomba no modo manual — opcional |
| `NIVEL_RAW` | `%IW0` | A0 | Entrada analógica | Sensor de nível (0 a 65472) |
| `BOMBA` | `%QX0.0` | D7 | Saída digital | **LED azul = bomba** |
| `LED_SISTEMA` | `%QX0.1` | D8 | Saída digital | LED verde — sistema ligado (opcional) |
| `LED_ALARME` | `%QX0.2` | D12 | Saída digital | LED vermelho — alarme (opcional) |
| `LED_MANUAL` | `%QX0.3` | D13 | Saída digital | LED amarelo — manual (também o LED “L” da placa) |

Variáveis internas acessadas pelo Python via Modbus (sem pino físico):

| Tag | Endereço | Modbus | Uso |
|---|---|---|---|
| `CMD_LIGA_REM` | `%QX1.0` | coil 8 | Comando LIGA vindo do Python (pulso) |
| `CMD_DESL_REM` | `%QX1.1` | coil 9 | Comando DESLIGA vindo do Python (pulso) |
| `CMD_RECONHECE` | `%QX1.2` | coil 10 | Rearme do alarme (pulso) |
| `SISTEMA_ON` | `%QX1.3` | coil 11 | Memória de selo |
| `DEMANDA` | `%QX1.4` | coil 12 | Memória da histerese |
| `ALARME` | `%QX1.5` | coil 13 | Alarme “bomba ligada sem encher” |
| `NIVEL_BAIXO` | `%QX1.6` | coil 14 | Nível ≤ SP_MIN |
| `NIVEL_ALTO` | `%QX1.7` | coil 15 | Nível ≥ SP_MAX |
| `SP_MIN` | `%QW3` | holding 3 | Setpoint que **liga** a bomba (padrão 9600) |
| `SP_MAX` | `%QW4` | holding 4 | Setpoint que **desliga** a bomba (padrão 28800) |

> No OpenPLC a entrada analógica vale `leitura do ADC × 64`. Ex.: ADC 150 → 9600; ADC 450 → 28800.

---

## 3. Montagem elétrica

![Diagrama de ligações](imagens/ligacoes.png)

**Montagem mínima (faça primeiro):**

1. **Sensor:** `−` → GND, `+` → 5V, `S` → **A0**.
2. **LED da bomba:** **D7** → resistor 220 Ω → perna **longa** (ânodo) do LED azul; perna curta → **GND**.
3. **DESLIGA:** um fio do **5V** ao **D3**. (Sem isso o sistema nunca liga, porque o Ladder entende que o botão de parada está pressionado.)

**Montagem completa (opcional):**

4. **Botões/chave (D2, D4, D5):** cada um liga o **+5 V** ao pino; do pino, um **resistor de 10 kΩ ao GND** (pull‑down — o OpenPLC não liga o pull‑up interno). Se tiver um botão **NF**, use-o no D3 no lugar do fio (5V → botão NF → D3, com 10 kΩ do D3 ao GND).
5. **LEDs D8, D12, D13:** pino → 220 Ω → LED → GND.

> Segurança: Arduino, protoboard e PC **longe da água**. Seque o sensor depois dos testes (as trilhas oxidam).

---

## 4. Passo 1 — Python e supervisório em modo simulação

Faça isso primeiro: confirma que o Python está pronto, sem depender do Arduino.

1. Instale o **Python 3** pelo site python.org (marque **“Add python.exe to PATH”** no instalador). O Tkinter já vem junto.
2. Abra o terminal (PowerShell ou o terminal do VS Code) e rode:

```powershell
cd C:\workspace\CLP_Parte_Pratica
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py --simular
```

3. Clique em **Ligar**. O nível sobe e desce entre as linhas SP_MIN e SP_MAX e a lâmpada **BOMBA** liga/desliga sozinha. O painel “Ladder ao vivo” mostra cada linha energizando (veja `docs/ROTEIRO_BANCA.md`).

> Se `py` não funcionar, use `python`.

---

## 5. Passo 2 — Instalar o OpenPLC Editor

1. Baixe o **OpenPLC Editor** para Windows no site oficial (**autonomylogic.com → Download**). A versão atual é a **v4** (tela inicial com “New Project / Open / Sign in”). Instale normalmente.
2. **Driver do Arduino:** ligue o Uno no USB e abra o **Gerenciador de Dispositivos → Portas (COM e LPT)**. Deve aparecer algo como `USB-SERIAL CH340 (COM3)`. Anote a **COM**.
    * Não aparece? Placas clone usam o chip **CH340**: instale o **driver CH340** e reconecte. Se ainda assim não aparecer, troque o cabo (alguns só carregam).
3. Feche a IDE do Arduino ou qualquer programa que use a porta COM.

---

## 6. Passo 3 — Criar o projeto e importar o Ladder

O programa Ladder já está pronto em `CLP_Nivel_Agua/plc.xml` (formato padrão **PLCopen XML**).

1. No OpenPLC Editor, clique em **New Project**.
2. Escolha o tipo de projeto (PLC), depois:
    * **Language:** **Ladder Diagram**
    * **Cyclic task:** **T#50ms**
    * **Pasta:** escolha uma **pasta vazia**, por exemplo crie `C:\workspace\CLP_Parte_Pratica\OpenPLC_projeto`.
    * **Create Project**.
3. Menu **File → Import PLCopen XML** → selecione `C:\workspace\CLP_Parte_Pratica\CLP_Nivel_Agua\plc.xml` → confirme a substituição do projeto.
4. Abra o programa **NivelAgua** na árvore do projeto (**Programs**). Confira:
    * a **tabela de variáveis** (nomes e endereços da seção 2);
    * as linhas do Ladder (compare com as figuras da seção 7).
5. **File → Save Project**.

> **Se a importação falhar** ou o desenho vier incompleto: desenhe as linhas à mão seguindo a seção 7 (≈ 30 min). Cadastre as variáveis **com os mesmos endereços** — senão o Python não encontra os valores. Alternativa: instalar o **OpenPLC Editor v3 (legado)**, que abre a pasta `CLP_Nivel_Agua` direto com **File → Open**.

---

## 7. O programa Ladder

![Ladder — linhas 1 a 5](imagens/ladder_linhas_1a5.png)

![Ladder — linhas 6 a 14](imagens/ladder_linhas_6a14.png)

| Linha | Lógica | Conceito de CLP demonstrado |
|---|---|---|
| 1 | `(BT_LIGA OU CMD_LIGA_REM OU SISTEMA_ON) E BT_DESLIGA E NÃO CMD_DESL_REM → SISTEMA_ON` | Partida/parada com **selo** (auto‑retenção) |
| 2 | `LE(NIVEL_RAW, SP_MIN) → NIVEL_BAIXO` | Leitura de **entrada analógica** e comparador |
| 3 | `GE(NIVEL_RAW, SP_MAX) → NIVEL_ALTO` | Comparador |
| 4–5 | `NIVEL_BAIXO → (S) DEMANDA` / `NIVEL_ALTO → (R) DEMANDA` | Bobinas **SET/RESET** = controle liga/desliga com **histerese** |
| 6 | `SISTEMA_ON E NÃO ALARME E [ (AUTO E DEMANDA) OU (MANUAL E BT_BOMBA_MAN E NÃO NIVEL_ALTO) ] → BOMBA` | Modos AUTO/MANUAL e **intertravamento** |
| 7 | `TON_SECO(IN := BOMBA, PT := 60 s).Q → (S) ALARME` | **Temporizador TON** como proteção |
| 8 | `NÃO BT_DESLIGA OU CMD_RECONHECE → (R) ALARME` | Rearme de alarme |
| 9–11 | `SISTEMA_ON → LED_SISTEMA`, `ALARME → LED_ALARME`, `CH_MANUAL → LED_MANUAL` | Sinalização |
| 12–14 | `CMD_x → (R) CMD_x` | Comandos remotos como **pulso** |

O arquivo `CLP_Nivel_Agua/NivelAgua_equivalente_ST.txt` traz o mesmo programa em Texto Estruturado (gerado pelo próprio OpenPLC a partir do Ladder) — útil para o relatório.

**Validação feita:** o Ladder foi convertido e compilado com o compilador do OpenPLC e testado em 17 cenários (partida, histerese, alarme, manual, comandos remotos, setpoints) — todos passaram.

---

## 8. Passo 4 — Configurar o Arduino e o Modbus no OpenPLC

**8.1 Dispositivo (placa):**

1. Na árvore do projeto, abra **Device**.
2. Em seleção de dispositivo, escolha **Arduino Uno**.
3. Em **porta de comunicação**, selecione a **COM** anotada (use o botão de atualizar se ela não aparecer).
4. Confira o mapa de pinos (padrão do Uno): entradas digitais **2, 3, 4, 5, 6**; saídas digitais **7, 8, 12, 13**; analógicas **A0–A5**. Não altere.
5. Se o editor pedir para instalar o pacote/núcleo **Arduino AVR**, aceite (precisa de internet).

**8.2 Modbus (para o Python conversar com o CLP):**

1. Na árvore, em **Servers**, clique em **+** e adicione um servidor **Modbus**.
2. No painel **Modbus Server**:
    * **Enabled / Enable Modbus server:** ligado
    * **Transport:** **Modbus RTU** (serial)
    * **Serial Port:** a porta padrão sugerida (Serial/USB)
    * **Baud Rate:** **115200**
    * **Slave ID:** **1**
3. Salve o projeto.

> Os nomes dos campos podem variar levemente entre versões do editor; o que importa é: **Modbus RTU, 115200, Slave ID 1**.

---

## 9. Passo 5 — Gravar (Transfer)

1. Arduino no USB (a bateria de 9 V pode ficar desconectada).
2. Clique em **Transfer Program to PLC** (barra de ferramentas).
3. Aguarde compilar e enviar (a primeira vez leva alguns minutos). Deve aparecer mensagem de sucesso.
4. **Feche o OpenPLC Editor** depois de gravar (ele pode deixar a porta COM ocupada).

**Teste sem PC:** com o fio 5V→D3 instalado, o sistema ainda está desligado (padrão). Ligue pelo botão D2 (se montado) ou pelo supervisório (passo 6). Com o sensor **seco** (nível baixo), o **LED azul (D7) acende**.

---

## 10. Passo 6 — Supervisório conectado ao Arduino

1. Confirme que o OpenPLC Editor e a IDE Arduino estão **fechados**.
2. No terminal:

```powershell
cd C:\workspace\CLP_Parte_Pratica
.\.venv\Scripts\Activate.ps1
python main.py
```

3. Em **Porta**, escolha a COM (botão **Atualizar** se não aparecer), **Slave ID = 1** e clique **Conectar**. O Uno reinicia ao abrir a porta; o programa espera ~3 s.
4. Deve aparecer **Conectado** em verde e o valor de **A0** mudando quando você mexe no sensor.
5. Clique **Ligar** → lâmpada “Sistema ligado” acende.

Painéis da tela:

* **Estado do CLP (Ladder):** lâmpadas das memórias e saídas do Ladder.
* **Comandos remotos:** Ligar, Desligar, Reconhecer alarme (pulsos Modbus; o Ladder executa e zera).
* **Setpoints:** em %; ao **Enviar**, vão para `%QW3`/`%QW4` e o **Ladder** passa a usá‑los (ao desligar o Arduino voltam ao padrão).
* **Registro CSV:** cada conexão gera `registros/ensaio_AAAAMMDD_HHMMSS.csv` — evidência dos testes.

![Tela do supervisório](imagens/supervisorio.png)

---

## 11. Passo 7 — Calibração e operação

**Calibração (uma vez):**

1. Supervisório conectado, copo **vazio** (sensor seco) → **Calibrar sensor: vazio** (canto superior direito).
2. Encha até o topo das trilhas do sensor → **Calibrar sensor: cheio**.
3. Setpoints: **SP_MIN = 25 %**, **SP_MAX = 75 %** → **Enviar setpoints**.

**Operação sem bomba (a equipe é a bomba):**

* **LED azul aceso** = o CLP mandou ligar a bomba → **coloque água** devagar com a seringa/colher.
* Quando o nível chegar a 75 %, o **LED apaga** → pare de colocar água.
* Para simular o **consumo**, retire água; abaixo de 25 % o LED acende de novo.
* Entre 25 % e 75 % o LED **mantém** o estado anterior: é a **histerese**.

---

## 12. Roteiro de testes (preencher e anexar ao relatório)

| # | Teste | Resultado esperado | OK? |
|---|---|---|---|
| 1 | Ligar (botão D2 ou supervisório) | `SISTEMA_ON` = 1; LED verde/lâmpada acesa | |
| 2 | Nível abaixo de 25 % | LED azul (BOMBA) acende | |
| 3 | Colocando água, entre 25 % e 75 % | LED azul continua aceso (histerese) | |
| 4 | Nível atinge 75 % | LED azul apaga | |
| 5 | Retirando água, entre 75 % e 25 % | LED azul continua apagado | |
| 6 | Desligar (supervisório, botão D3 ou tirar o fio 5V→D3) | Sistema e bomba desligam | |
| 7 | MANUAL (D4) + botão D5 — se montados | LED azul só acende com o botão pressionado | |
| 8 | MANUAL com nível ≥ 75 % | LED azul **não** acende (intertravamento) | |
| 9 | Deixar o LED azul aceso > 60 s **sem colocar água** | ALARME: lâmpada de alarme; LED azul apaga | |
| 10 | Reconhecer alarme (supervisório) ou DESLIGA | Alarme rearma | |
| 11 | Mudar setpoints pelo supervisório (ex.: 40 % / 60 %) | LED liga/desliga nos novos níveis | |
| 12 | **Desconectar o USB** (Arduino na bateria 9 V) | Controle continua — prova de que a lógica está no CLP | |

### Evolução para bomba real (opcional, sem mudar o Ladder)

* **Ponte H L298N:** **IN1 ← D7**, **IN2 → GND**, jumper **ENA** colocado; bomba **DC 3–6 V** em **OUT1/OUT2**; 4 pilhas AA no borne **12V/VS** e **GND**; **GND comum** com o Arduino; tire o jumper **5V‑EN** e ligue o borne **5V** ao 5V do Arduino.
* **Módulo relé de 2 canais:** costuma ser ativado em **LOW** — exigiria inverter a saída BOMBA no Ladder.
* **Não usar** a bomba de 110–240 V AC no protótipo.

---

## 13. Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| COM não aparece | Driver CH340 / cabo só de carga | Instalar driver CH340; trocar cabo |
| Erro ao gravar (`not in sync`, `access denied`) | Porta errada ou ocupada | Fechar outros programas, reconectar USB, conferir COM |
| Sistema não liga | D3 em 0 (sem fio 5V→D3 ou botão NA no D3) | Instalar o fio 5V→D3 |
| Python: “Nao foi possivel abrir a porta” | Porta ocupada | Fechar OpenPLC/IDE Arduino |
| Python: “Falha Modbus” | Modbus não habilitado ou Slave ID diferente | Servidor Modbus: RTU, 115200, ID 1; regravar |
| LED “L” da placa piscando/aceso | D13 = LED_MANUAL; D4 solto | Normal sem a chave; com a chave, use o 10 kΩ |
| Alarme dispara rápido | Mais de 60 s com LED azul aceso sem encher | Colocar água mais rápido ou clicar Reconhecer |
| Leitura do sensor oscila | Água agitada / sensor torto | Colocar água devagar, sensor na vertical |

---

## 14. Arquivos do pacote

```
CLP_Nivel_Agua/                 programa Ladder (PLCopen XML)
   plc.xml, beremiz.xml
   NivelAgua_equivalente_ST.txt
main.py                         ponto de entrada do supervisório
src/                            código do supervisório (ver README.md)
tests/                          testes (Ladder Python = plc.xml, cenários, mapa Modbus)
docs/                           matriz de rastreabilidade e roteiro da apresentação
requirements.txt                dependências Python
imagens/                        diagramas (ligações, Ladder, tela)
slides/                         apresentação da parte prática (.pptx)
GUIA_DE_MONTAGEM.md / .pdf      este guia
```
