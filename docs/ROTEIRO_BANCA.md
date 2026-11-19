# Roteiro de apresentação — Controle de Nível de Água (CLP)

Roteiro para demonstrar o simulador ao vivo, mostrando **o que cada botão faz** e **em qual ponto do Ladder ele age**.
A tabela completa de tags está em [MATRIZ_RASTREABILIDADE.md](MATRIZ_RASTREABILIDADE.md). A versão interativa deste guia é `guia_banca.html`.

---

## 0. Antes de entrar na sala (5 min)

```powershell
cd C:\workspace\CLP_Parte_Pratica
.\.venv\Scripts\Activate.ps1
python -m unittest            # tem que mostrar: Ran 12 tests ... OK
python main.py                # abre a tela maximizada, já com o CLP simulado rodando
```

- [ ] Feche notificações, navegador e outras janelas. Deixe só a tela do simulador.
- [ ] (Opcional) Deixe o **OpenPLC Editor** aberto com `CLP_Nivel_Agua` numa segunda janela, para mostrar o Ladder original.
- [ ] Tenha este roteiro e a matriz à mão (impressos, num segundo monitor ou no celular).
- [ ] Se algo travar, feche e rode `python main.py` de novo. O estado sempre volta ao inicial do Ladder: SP_MIN = 9600, SP_MAX = 28800, tudo desligado.

---

## 1. Abertura (30 s): a frase que responde metade das perguntas

> "O programa de controle é o **Ladder** que fiz no OpenPLC Editor, 14 linhas, no arquivo `CLP_Nivel_Agua/plc.xml`. O simulador em Python executa essas mesmas 14 linhas a cada 50 ms, como um CLP: lê os botões e o sensor, executa a linha 1 até a 14 e atualiza as saídas. Cada contato e bobina do simulador tem o **mesmo localId** do `plc.xml`, e um teste automático confere essa igualdade. A tela só aperta botões, envia comandos e mostra o estado. Quem liga a bomba é sempre o Ladder."

## 2. Tour pela tela (1 min)

| Região | O que é | Onde está no código |
|---|---|---|
| **Esquerda**: reservatório + lâmpadas | O processo simulado, as **saídas %QX0.x** e as **memórias %QX1.3–1.7** (só leitura) | `interface/desenho.py`, `interface/painel_controles.py` (PainelSaidas) |
| **Centro**: "Ladder ao vivo" | As 14 linhas desenhadas a partir da tabela do Ladder, atualizadas a cada leitura | `interface/painel_rastreio.py`, que usa `clp/ladder.py` |
| **Centro, embaixo**: Eventos | Toda tag que mudou e **qual linha a escreveu**, na ordem das linhas | `interface/janela.py` → `_detectar_mudancas` |
| **Direita**: controles | Painel de botões (**%IX**), comandos da IHM (**%QX1.0–1.2**), setpoints (**%QW3/%QW4**) e a falha do processo | `interface/painel_controles.py` |

Como ler o painel do Ladder:
- **Verde** = contato **fechado** (passa energia).
- **Cinza** = contato **aberto**.
- **Azul** = bobina energizada.
- **Número da linha verde** = linha energizada.

Duas técnicas para usar o tempo todo:
1. **Passe o mouse** sobre qualquer controle ou lâmpada. A tag fica **amarela** em todas as linhas do Ladder onde aparece, e embaixo aparece "lido em … · escrito em …".
2. **Clique numa linha** do Ladder. Embaixo aparece **por que** ela está ou não energizada, contato por contato.

---

## 3. Demonstrações, passo a passo

Cada demonstração segue o mesmo formato: o que fazer, o que mostrar na tela, onde fica no Ladder e o que dizer.

### D1 — Partida com selo (L1, L9)
1. Passe o mouse sobre **BT_LIGA** e mostre que ele aparece só na **L01**.
2. **Segure** o botão "segure" de BT_LIGA. Na L01, o contato `┤BT_LIGA├` fica verde e a bobina `( SISTEMA_ON )` fica azul.
3. **Solte.** O sistema continua ligado, porque agora quem fecha o ramo é o contato `┤SISTEMA_ON├`, em paralelo. Isso é o **selo** (auto-retenção).
4. Mostre a **L09** acendendo `LED_SISTEMA` e o evento `SISTEMA_ON 0→1 (escrito em L1)`.
> "O botão é pulsador. Quem mantém o sistema ligado é o contato de selo da própria bobina."

### D2 — Parada com botão NF (L1, L8)
1. Passe o mouse sobre **BT_DESLIGA**: ele é lido em **L1 e L8**.
2. Mostre a lâmpada: em repouso ela já está **acesa** (= 1), porque o botão é **normalmente fechado**.
3. **Segure** "segure (abre)". O contato `┤BT_DESLIGA├` da L01 fica cinza, o selo cai e `SISTEMA_ON` vai a 0.
> "Usei NF por segurança: se o fio romper, a entrada vai a 0 e o sistema **desliga**, em vez de ficar impossível de desligar."

### D3 — Comandos da IHM são pulsos (L1, L12–L14)
1. Clique em **Ligar**. O evento mostra `VOCE CMD_LIGA_REM := 1 (%QX1.0)`. A L01 fecha pelo ramo `┤CMD_LIGA_REM├`.
2. Mostre a **L12**: `┤CMD_LIGA_REM├──(R CMD_LIGA_REM)`. O próprio Ladder **zera o bit no mesmo ciclo**. Às vezes o log mostra `CMD_LIGA_REM 0→1 (pulso da tela)` seguido de `1→0 (zerado em L12)`.
3. Clique em **Desligar**: o contato **NF** `┤/CMD_DESL_REM├` em série abre a L01.
> "O comando é um pulso: a IHM liga o bit e o Ladder o zera depois de usar. Se a IHM travar, o bit não fica preso em 1."

### D4 — Controle automático com histerese (L2–L6)
*Comece com o sistema ligado, no modo AUTO. O nível começa em ~35 % e vai descendo.*
1. Clique na **L06** e mostre a explicação: "Bloqueado por: DEMANDA está em 0". **Ligar não basta**, porque falta a demanda.
2. Quando o nível chega a **SP_MIN** (25 %), a **L02** fecha (`NIVEL_RAW <= SP_MIN`), a bobina `NIVEL_BAIXO` acende e a **L04** dá **SET** em `DEMANDA`. A **L06** energiza e a `BOMBA` liga.
3. O nível sobe e passa de 25 %. A L02 abre, mas **DEMANDA continua 1**, porque foi um SET.
4. Em **SP_MAX** (75 %), a **L03** fecha, a **L05** dá **RESET** em `DEMANDA` e a bomba desliga.
> "Entre os dois setpoints a bomba mantém o estado anterior. Essa é a **histerese**, que evita liga-desliga rápido. Ela é feita com uma bobina SET e uma RESET."

### D5 — Setpoints (L2, L3)
1. Mude para **40** e **60** e clique em **Enviar setpoints**. O evento mostra `SP_MIN := 15360 (40%) (%QW3) → lido em L2`.
2. As linhas SP_MIN/SP_MAX do reservatório e os números das **L02/L03** mudam na hora.
> "O CLP compara **valores brutos** (`NIVEL_RAW`, de 0 a 65472). A porcentagem existe só na tela."

### D6 — Modo manual e intertravamento (L6, L11)
1. Passe o mouse sobre **CH_MANUAL**: lido em **L6 e L11**.
2. Marque **MANUAL**. Na L06, o ramo de cima (`┤/CH_MANUAL├─┤DEMANDA├`) **abre** e o de baixo passa a valer. A **L11** acende `LED_MANUAL`.
3. **Segure BT_BOMBA_MAN**. A bomba liga enquanto você segura, sem depender da DEMANDA.
4. Continue segurando até o nível chegar a SP_MAX. O contato **NF** `┤/NIVEL_ALTO├` abre e a bomba **desliga mesmo com o botão apertado**.
> "No manual o operador comanda, mas o Ladder **intertrava**: não deixa transbordar. Além disso, `┤SISTEMA_ON├` e `┤/ALARME├` estão em série **antes** dos dois ramos, então valem para AUTO e MANUAL."

### D7 — Alarme de bomba a seco (L7, L6, L8, L10, L14)
*Leva 60 s. Comece logo depois que a bomba ligar no D4 e vá explicando outra coisa enquanto o tempo conta.*
1. Marque **"Falha: bomba gira a seco"**. Deixe claro que isso é o **processo**, não uma tag do CLP: a bomba liga, mas não entra água.
2. Com a bomba ligada, a **L07** mostra `TON_SECO PT=60s ET=…` contando.
3. Aos 60 s, o `TON_SECO.Q` dá **SET** em `ALARME`. No **ciclo seguinte**, o contato `┤/ALARME├` da **L06** abre e a bomba desliga. A **L10** acende `LED_ALARME`.
4. **Desmarque a falha** e clique em **Reconhecer**. A **L08** dá **RESET** em ALARME e a **L14** zera o pulso.
> "O alarme é SET, então fica travado até alguém reconhecer. O rearme é pela L08: comando Reconhecer ou o botão DESLIGA."

---

## 4. Perguntas difíceis e onde está a resposta

| Pergunta | Resposta | Onde mostrar |
|---|---|---|
| "Por que a bomba **não liga** se eu cliquei em Ligar?" | A L06 precisa de SISTEMA_ON **e** NÃO ALARME **e** (AUTO e DEMANDA, ou MANUAL e botão e NÃO NÍVEL ALTO). No AUTO, DEMANDA só vai a 1 quando o nível chega em SP_MIN (L04). | Clique na **L06**: a explicação diz qual contato está aberto. |
| "Onde o **ALARME é resetado**?" | Só na **L08**, bobina (R), por `┤/BT_DESLIGA├` **OU** `┤CMD_RECONHECE├`. O SET é na L07. | Passe o mouse em ALARME: "escrito em L7 (SET), L8 (RESET)". Matriz, seção 4. |
| "Onde **DEMANDA** é resetada?" | **L05** (R), quando NIVEL_ALTO = 1. O SET é na **L04**. | Matriz, seção 4, linha DEMANDA: `S` em L4 e `R` em L5. |
| "Se eu apertar LIGA e DESLIGA juntos?" | **DESLIGA vence**: BT_DESLIGA está em **série** depois do paralelo dos LIGA. | L01. Teste `test_desliga_tem_prioridade`. |
| "Por que o botão **LIGA não funciona** com o DESLIGA apertado?" | Mesmo motivo: o contato em série da L01 está aberto. | L01 com BT_DESLIGA cinza. |
| "Se SP_MIN ficar maior que SP_MAX, o que acontece?" | NIVEL_BAIXO e NIVEL_ALTO podem ser 1 juntos. A L04 dá SET e a L05, que vem **depois** na varredura, dá RESET. **Vence o RESET** (desliga). A tela não deixa enviar isso: exige SP_MIN < SP_MAX e 10 % de diferença. | Ordem das linhas. `janela.py → enviar_setpoints`. |
| "Em que ordem o CLP executa?" | De cima para baixo, L1 até L14, a cada **50 ms** (`TASK TarefaPrincipal INTERVAL := T#50ms`). Ciclo: lê entradas → executa → escreve saídas. | `clp/simulado.py → _ciclo` e `clp/ladder.py → varredura`. |
| "Quando o alarme dispara, a bomba desliga **na hora**?" | No **ciclo seguinte** (50 ms depois). A L06, que usa ALARME, é executada **antes** da L07, que seta ALARME. | Ordem L6 → L7. Teste `test_alarme_bomba_a_seco_e_rearme`. |
| "O alarme rearma sozinho?" | Não. É bobina **SET** (L07), fica 1 até o RESET da L08. | L07 `(S ALARME)`. |
| "Depois do alarme, o temporizador continua contando?" | Não. A bomba desliga, a entrada do TON (`┤BOMBA├`) abre e o TON zera. Se rearmar com a falha ainda presente, ele conta 60 s de novo. | L07 mostrando ET. |
| "A tela consegue ligar a bomba direto?" | Não. A BOMBA (%QX0.0) só é escrita pela **L06**. A tela só escreve os comandos (%QX1.0–1.2) e os setpoints (%QW3–4). Mesmo que escrevesse a BOMBA, a L06 sobrescreveria no ciclo seguinte. | Matriz, seção 2: BOMBA "escrita em L6 (bobina)". |
| "Por que as memórias estão em **%QX1.x** e não em variáveis internas?" | No OpenPLC, só variáveis **com endereço** ficam visíveis para uma IHM. Coloquei as memórias em %QX1.3–1.7 para a tela conseguir **lê-las**. | `tags.py`, comentário "Memorias internas". |
| "Por que NIVEL_RAW vai até 65472?" | É a escala do OpenPLC: a leitura do conversor A/D, de 0 a 1023, multiplicada por 64. O simulador usa a mesma escala. | `tags.py → ESCALA_ADC`. |
| "Por que um botão NF para desligar?" | Segurança (*fail-safe*): fio rompido ou mau contato = 0 = desliga. | L01 e L08. |
| "Como você garante que a simulação é igual ao Ladder?" | A tabela `ladder.py` tem os **mesmos localId** do `plc.xml`, e o teste `TabelaIgualAoPlcXml` compara cada contato (variável, NA/NF), cada bobina (comum/SET/RESET) e cada endereço. Se alguém mudar um lado sem mudar o outro, o teste falha. | `python -m unittest -v`. |
| "Os setpoints ficam salvos?" | Não. Toda vez que o simulador abre, eles voltam ao valor inicial declarado no Ladder (9600/28800), como um CLP reiniciado. | Declaração `SP_MIN AT %QW3 : UINT := 9600`. |

---

## 5. O que é simulado (diga antes que perguntem)

- **O CLP** é o Python executando as 14 linhas do Ladder a cada 50 ms (`clp/simulado.py`). A lógica é a do `plc.xml`, conferida pelos testes.
- **Os botões** são os da tela. Eles mudam as entradas `%IX`, como um dedo no painel. A tela não consegue escrever as entradas pelo caminho da IHM: só pelo "painel".
- **O reservatório e o sensor** ficam em `clp/processo.py`: a bomba enche 4 %/s e o consumo esvazia 1,5 %/s. A falha "bomba a seco" corta a entrada de água.
- **A tela lê o CLP a cada 200 ms**, mais devagar que o ciclo de 50 ms. Um pulso de comando dura um ciclo, então nem sempre aparece aceso no painel. O log de eventos é que registra o envio.
- **Os dois setpoints são escritos um de cada vez**. Entre as duas escritas pode passar um ciclo com só um deles novo.

## 6. Onde está cada coisa no código

| Arquivo | Responsabilidade |
|---|---|
| `CLP_Nivel_Agua/plc.xml` | **O Ladder de verdade**, feito no OpenPLC Editor |
| `src/tags.py` | Tabela única de tags: nome no Ladder → endereço IEC → descrição |
| `src/clp/ladder.py` | As 14 linhas como tabela (mesmos localId do plc.xml) e a varredura |
| `src/clp/simulado.py` | CLP simulado: ciclo de 50 ms (entradas → Ladder → saídas) |
| `src/clp/processo.py` | Reservatório e sensor simulados (fora do CLP) |
| `src/interface/` | Tela: `janela.py` (montagem e eventos), `painel_rastreio.py` (Ladder ao vivo), `painel_controles.py` (botões e lâmpadas) |
| `src/extras/` | Conversão % ↔ valor bruto e registro CSV (`--registrar`) |
| `tests/test_ladder.py` | Igualdade com o plc.xml e cenários do Ladder |
